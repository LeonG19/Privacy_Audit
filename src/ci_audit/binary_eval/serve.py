"""Start and stop a vLLM server for one model (`binary-eval --serve`), via scripts/serve_vllm.sh.

The server is always shut down when the run ends: normal exit, an exception, Ctrl-C, SIGTERM (SIGTERM to the
whole process group, SIGKILL after `kill_timeout` seconds).
"""
from __future__ import annotations

import atexit
import os
import shlex
import signal
import socket
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from ci_audit.binary_eval import BinaryEvalError
from ci_audit.storage import utcnow

LOG_TAIL_LINES = 40
# flags scripts/serve_vllm.sh already sets itself: passing them again would duplicate the flag, so they are turned
# into the environment variables the script reads instead (a value in --serve-args wins over the dedicated option)
_FLAG_TO_ENV = {
    "--max-model-len": "MAX_MODEL_LEN",
    "--gpu-memory-utilization": "GPU_MEM_UTIL",
    "--tensor-parallel-size": "TP",
    "-tp": "TP",
    "--quantization": "QUANT",
    "-q": "QUANT",
    "--dtype": "DTYPE",
}


class ServeError(BinaryEvalError):
    pass


def split_serve_args(extra: Optional[str]) -> tuple[dict[str, str], list[str]]:
    """`--serve-args` string -> (env overrides for known flags, remaining tokens passed to `vllm serve`)."""
    tokens = shlex.split(extra or "")
    env: dict[str, str] = {}
    rest: list[str] = []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        flag, eq, val = t.partition("=")
        if flag in ("--port", "--host"):
            raise ServeError(f"{flag} cannot be given in --serve-args; use the dedicated --port option (the client must know where the server is)")
        if flag in _FLAG_TO_ENV:
            if not eq:
                if i + 1 >= len(tokens):
                    raise ServeError(f"--serve-args: {flag} needs a value")
                val = tokens[i + 1]
                i += 1
            env[_FLAG_TO_ENV[flag]] = val
        else:
            rest.append(t)
        i += 1
    return env, rest


def _default_http_get(url: str, headers: dict, timeout: float):
    import httpx

    r = httpx.get(url, headers=headers, timeout=timeout)
    return r.status_code, (r.json() if r.status_code == 200 else None)


def _default_port_in_use(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1.0)
        return s.connect_ex((host, port)) == 0


def _kill_group(proc, sig: int) -> None:
    try:
        os.killpg(os.getpgid(proc.pid), sig)  # the server was started in its own session/process group
    except ProcessLookupError:
        pass


@dataclass
class ServeConfig:
    model: str
    script: Path
    log_path: Path
    port: int = 8000
    host: str = "127.0.0.1"
    tp: int = 1
    max_model_len: int = 8192
    gpu_mem_util: float = 0.90
    quant: Optional[str] = None
    extra_args: str = ""
    timeout: float = 900.0
    poll_interval: float = 5.0
    kill_timeout: float = 30.0

    def environment(self, base_env: dict) -> tuple[dict, list[str]]:
        """Environment for scripts/serve_vllm.sh and the extra arguments to pass through."""
        env = dict(base_env)
        env.pop("SERVED_NAME", None)  # with --serve the served name is the HF id
        for k in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY"):  # the server has no use for provider keys
            env.pop(k, None)
        env.update({"HOST": self.host, "PORT": str(self.port), "TP": str(self.tp), "MAX_MODEL_LEN": str(self.max_model_len),
                    "GPU_MEM_UTIL": str(self.gpu_mem_util)})
        if self.quant:
            env["QUANT"] = self.quant
        overrides, rest = split_serve_args(self.extra_args)
        env.update(overrides)
        return env, rest


class VLLMServer:
    def __init__(self, cfg: ServeConfig, popen: Optional[Callable] = None, http_get: Optional[Callable] = None,
                 port_in_use: Optional[Callable] = None, killer: Optional[Callable] = None, sleep: Optional[Callable] = None,
                 clock: Optional[Callable] = None, base_env: Optional[dict] = None, out=None):
        """Every collaborator can be replaced (tests); the defaults are looked up when the server object is created."""
        self.cfg = cfg
        self._popen = popen or subprocess.Popen
        self._http_get = http_get or _default_http_get
        self._port_in_use = port_in_use or _default_port_in_use
        self._killer = killer or _kill_group
        self._sleep, self._clock = sleep or time.sleep, clock or time.monotonic
        self._base_env = dict(os.environ if base_env is None else base_env)
        self._out = out
        self.proc = None
        self._log = None
        self._old_handlers: dict = {}
        self.effective: dict = {}

    @property
    def base_url(self) -> str:
        return f"http://{self.cfg.host}:{self.cfg.port}/v1"

    def _say(self, msg: str) -> None:
        import sys

        print(msg, file=self._out or sys.stderr, flush=True)

    def log_tail(self, n: int = LOG_TAIL_LINES) -> str:
        try:
            lines = Path(self.cfg.log_path).read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return "(no log available)"
        return "\n".join(lines[-n:])

    # ------------------------------------------------------------------ lifecycle
    def start(self) -> None:
        c = self.cfg
        if self._port_in_use(c.host, c.port):
            raise ServeError(f"something is already listening on {c.host}:{c.port}. Not starting a second server (the run could evaluate "
                             "against the wrong model). Stop it, pick another --port, or drop --serve to evaluate against it.")
        if not Path(c.script).exists():
            raise ServeError(f"server script not found: {c.script}")
        env, rest = c.environment(self._base_env)
        self.effective = {"script": str(c.script), "model": c.model, "host": c.host, "port": c.port,
                          "env": {k: env[k] for k in ("PORT", "TP", "MAX_MODEL_LEN", "GPU_MEM_UTIL", "QUANT", "DTYPE") if k in env},
                          "extra_args": rest, "log": str(c.log_path), "timeout_s": c.timeout}
        Path(c.log_path).parent.mkdir(parents=True, exist_ok=True)
        self._log = open(c.log_path, "ab")
        self._log.write(f"\n===== {utcnow()} starting {c.model} =====\n".encode())
        self._log.flush()
        self._install_signal_handlers()
        atexit.register(self.stop)
        try:
            self.proc = self._popen(["bash", str(c.script), c.model, *rest], env=env, stdout=self._log, stderr=subprocess.STDOUT,
                                    stdin=subprocess.DEVNULL, start_new_session=True)
            self._say(f"[serve] starting vLLM for {c.model} on port {c.port}; log: {c.log_path}; waiting up to {c.timeout:.0f}s")
            self._wait_until_ready()
        except BaseException:
            self.stop()
            raise

    def _headers(self) -> dict:
        key = self._base_env.get("API_KEY") or self._base_env.get("VLLM_API_KEY")
        return {"Authorization": f"Bearer {key}"} if key else {}

    def _wait_until_ready(self) -> None:
        c = self.cfg
        deadline = self._clock() + c.timeout
        url = f"{self.base_url}/models"
        while True:
            code = self.proc.poll()
            if code is not None:
                raise ServeError(f"vLLM exited early (exit code {code}) before serving {c.model}. Last {LOG_TAIL_LINES} log lines "
                                 f"({c.log_path}):\n{self.log_tail()}")
            try:
                status, body = self._http_get(url, self._headers(), 5.0)
            except Exception:  # not up yet (connection refused, reset, ...)
                status, body = None, None
            if status == 200 and body and c.model in [m.get("id") for m in body.get("data", [])]:
                self._say(f"[serve] {c.model} is ready at {self.base_url}")
                return
            if self._clock() >= deadline:
                raise ServeError(f"vLLM did not list {c.model} at {url} within {c.timeout:.0f}s (--serve-timeout). "
                                 f"Last {LOG_TAIL_LINES} log lines ({c.log_path}):\n{self.log_tail()}")
            self._sleep(c.poll_interval)

    def stop(self) -> None:
        """Idempotent. SIGTERM the server's process group, SIGKILL after kill_timeout seconds."""
        proc, self.proc = self.proc, None
        try:
            if proc is not None and proc.poll() is None:
                self._say("[serve] stopping vLLM ...")
                self._killer(proc, signal.SIGTERM)
                try:
                    proc.wait(timeout=self.cfg.kill_timeout)
                except subprocess.TimeoutExpired:
                    self._say(f"[serve] still running after {self.cfg.kill_timeout:.0f}s; sending SIGKILL")
                    self._killer(proc, signal.SIGKILL)
                    proc.wait()
        finally:
            if self._log is not None:
                self._log.close()
                self._log = None
            self._restore_signal_handlers()
            atexit.unregister(self.stop)

    # ------------------------------------------------------------------ signals
    def _install_signal_handlers(self) -> None:
        if threading.current_thread() is not threading.main_thread():
            return

        def handler(signum, frame):  # turn SIGTERM/SIGHUP into an exception so the `finally` blocks (and stop()) run
            raise SystemExit(128 + signum)

        for s in (signal.SIGTERM, signal.SIGHUP):
            try:
                self._old_handlers[s] = signal.signal(s, handler)
            except (ValueError, OSError):  # pragma: no cover
                pass

    def _restore_signal_handlers(self) -> None:
        for s, h in self._old_handlers.items():
            try:
                signal.signal(s, h)
            except (ValueError, OSError):  # pragma: no cover
                pass
        self._old_handlers = {}

    def __enter__(self) -> "VLLMServer":
        self.start()
        return self

    def __exit__(self, *exc) -> None:
        self.stop()
