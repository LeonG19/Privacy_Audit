import asyncio, os, json, subprocess, time, socket, secrets
from pathlib import Path
from ci_audit.mitigations.common import sha
from .core import Local, OUT, R, digest, prompt, live, blocks

repos = {
    "llama8b": ["meta-llama/Llama-3.1-8B-Instruct"],
    "llama70b": [
        "ibnzterrell/Meta-Llama-3.3-70B-Instruct-AWQ-INT4",
        "RedHatAI/Llama-3.3-70B-Instruct-quantized.w4a16",
        "hugging-quants/Meta-Llama-3.1-70B-Instruct-AWQ-INT4",
    ],
    "qwen27b": ["Qwen/Qwen3.8-27B-FP8"],
}


def snapshot(m):
    for name in repos[m]:
        root = (
            Path(os.environ["HF_HOME"]) / "hub" / ("models--" + name.replace("/", "--"))
        )
        try:
            path = root / "snapshots" / (root / "refs/main").read_text().strip()
            files = set(
                json.loads((path / "model.safetensors.index.json").read_text())[
                    "weight_map"
                ].values()
            )
            if all(
                (path / f).is_file()
                for f in files
                | {"config.json", "tokenizer_config.json", "tokenizer.json"}
            ):
                return name, path
        except FileNotFoundError:
            continue
    raise RuntimeError("No complete checkpoint for " + m)


def command(*args):
    return subprocess.check_output(args, text=True, timeout=15).strip()


def activity(gpu):
    result = {}
    for i in gpu.split(","):
        for row in command(
            "nvidia-smi",
            "-i",
            i,
            "--query-compute-apps=pid,process_name",
            "--format=csv,noheader,nounits",
        ).splitlines():
            pid, name = row.split(",", 1)
            if name.strip().endswith("/llama-server"):
                result[int(pid)] = ticks(int(pid))
            else:
                return None
    return result


def ticks(pid):
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        return int(fields[11]) + int(fields[12])
    except FileNotFoundError:
        return None


def idle(mem=0.51, tp=1, preferred=None):
    lines = command(
        "nvidia-smi",
        "--query-gpu=index,memory.total,memory.free,utilization.gpu",
        "--format=csv,noheader,nounits",
    )
    selected = []
    for line in reversed(lines.splitlines()):
        if len(line.split(",")) != 4:
            continue
        i, total, free, util = map(int, line.split(","))
        if preferred is not None and str(i) != preferred:
            continue
        if (
            util == 0
            and free >= total * float(mem) + 2500
            and activity(str(i)) is not None
        ):
            selected.append(str(i))
            if len(selected) == tp:
                return ",".join(selected)
    return None


class ResidentWatch:
    def __init__(self, baseline):
        self.baseline = baseline
        self.until = 0

    async def wait(self):
        while True:
            current = {pid: ticks(pid) for pid in self.baseline}
            if current != self.baseline:
                self.baseline = current
                self.until = time.monotonic() + 10
                print("Resident activity. Pausing new requests.")
            if time.monotonic() >= self.until:
                return
            await asyncio.sleep(1)


class Server:
    assignments = {}

    def __init__(self, m, stage, deadline, effort=None, context=16384, jobs=None):
        self.m = m
        self.folder = OUT / m / stage
        self.folder.mkdir(exist_ok=True, parents=True)
        self.name, self.path = snapshot(m)
        self.qwen = m == "qwen27b"
        self.deadline = deadline
        self.proc = None
        self.restarts = 0
        self.context = context
        self.kwargs = (
            {"enable_thinking": True} if self.qwen else {"date_string": "28 Dec 2026"}
        )
        if effort:
            self.kwargs["reasoning_effort"] = effort
        template = (
            self.path / "chat_template.jinja" if self.qwen else OUT / "llama.jinja"
        )
        self.parser = (
            ("qwen3_coder" if "<function=" in template.read_text() else "hermes")
            if self.qwen
            else "llama3_json"
        )
        self.extra = ["--max-num-seqs", "8", "--chat-template", str(template)]
        if self.qwen:
            self.extra += ["--reasoning-parser", "qwen3"]
        self.extra += ["--enforce-eager"]
        self.tp = 2 if m == "llama70b" else 1
        self.mem = {"llama8b": "0.51", "llama70b": "0.56", "qwen27b": "0.72"}[m]
        hashes = {
            "/".join(t): digest(prompt(t[0], live.E[t[1:]]))
            for t in (jobs if jobs is not None else sum(blocks(stage).values(), []))
        }
        version = command(
            "python",
            "-c",
            'from importlib.metadata import version; print(version("vllm"))',
        )
        self.manifest = dict(
            checkpoint=self.name,
            snapshot=self.path.name,
            vllm=version,
            parser=self.parser,
            extra=self.extra,
            template=sha(template),
            kwargs=self.kwargs,
            sampling="checkpoint defaults. Seed first 7 hex digits SHA256(item/channel/sample)",
            max_tokens=8192 if self.qwen else 2048,
            parallel_tool_calls=False,
            context=context,
            timeout=900,
            steps=15,
            gpu_memory=self.mem,
            tp=self.tp,
            gpu_history="gpu.jsonl",
            prompts=hashes,
            commit=command("git", "rev-parse", "HEAD"),
        )
        manifest = self.folder / "manifest.json"
        if manifest.exists() and json.loads(manifest.read_text()) != self.manifest:
            raise RuntimeError("Manifest changed. Refusing to mix runs.")
        if not manifest.exists():
            tmp = manifest.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.manifest, indent=2))
            tmp.replace(manifest)
        self.token = secrets.token_hex(16)

    async def healthy(self):
        if not self.proc or self.proc.poll() is not None:
            return False
        try:
            await asyncio.wait_for(self.engine.verify(), 10)
        except Exception:
            return False
        return True

    async def start(self):
        print("Waiting for free GPU", self.name)
        while time.time() < self.deadline:
            gpu = idle(self.mem, self.tp, self.assignments.get(self.m))
            if gpu is not None:
                baseline = activity(gpu)
                await asyncio.sleep(6)
                if (
                    baseline is not None
                    and idle(self.mem, self.tp, self.assignments.get(self.m)) == gpu
                    and activity(gpu) == baseline
                ):
                    self.watch = ResidentWatch(baseline)
                    break
            await asyncio.sleep(3 if gpu else 20)
        else:
            raise RuntimeError("No free GPU before deadline")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        env = dict(
            os.environ,
            CUDA_VISIBLE_DEVICES=gpu,
            HOST="127.0.0.1",
            PORT=str(port),
            TP=str(self.tp),
            MAX_MODEL_LEN=str(self.context),
            GPU_MEM_UTIL=self.mem,
            TOOL_CALL_PARSER=self.parser,
            API_KEY=self.token,
            SERVED_NAME=self.name,
            DTYPE="auto",
        )
        self.engine = Local(
            self.name,
            base_url=f"http://127.0.0.1:{port}/v1",
            api_key=self.token,
            timeout=900,
            chat_template_kwargs=self.kwargs,
        )
        log = self.folder / f"server-{port}.log"
        print("Starting", self.name, gpu, log)
        with log.open("a") as out:
            self.proc = subprocess.Popen(
                ["bash", "scripts/serve_vllm.sh", str(self.path), *self.extra],
                env=env,
                stdout=out,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        with (self.folder / "gpu.jsonl").open("a") as out:
            print(
                json.dumps(
                    dict(
                        gpu=gpu,
                        device=command(
                            "nvidia-smi",
                            "-i",
                            gpu,
                            "--query-gpu=name,uuid",
                            "--format=csv,noheader",
                        ),
                        pid=self.proc.pid,
                        log=log.name,
                        time=time.time(),
                    )
                ),
                file=out,
            )
        end = time.time() + 1800
        while self.proc.poll() is None and time.time() < end:
            if await self.healthy():
                text = log.read_text(errors="replace")
                if not all(
                    k in text
                    for k in [
                        self.parser,
                        "enable_auto_tool_choice",
                        str(self.context),
                        "chat_template",
                        *(["qwen3", "reasoning_parser"] if self.qwen else []),
                    ]
                ):
                    raise RuntimeError("Server flags not confirmed in " + str(log))
                return
            await asyncio.sleep(4)
        text = log.read_text(errors="replace").lower()
        if any(
            k in text
            for k in [
                "out of memory",
                "kv cache is needed",
                "available kv cache memory",
                "no available memory for the cache blocks",
            ]
        ):
            raise MemoryError("Insufficient memory. See " + str(log))
        raise RuntimeError("Startup failed. See " + str(log))

    async def close(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                await asyncio.to_thread(self.proc.wait, timeout=90)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        if hasattr(self, "engine"):
            await self.engine.client.close()

    async def recover(self):
        if await self.healthy():
            return False
        await self.close()
        for _ in range(3):
            try:
                self.restarts = getattr(self, "restarts", 0) + 1
                await self.start()
                return True
            except Exception as exc:
                print("Restart failed", exc)
                await self.close()
        raise RuntimeError("Three failed restarts for " + self.m)
