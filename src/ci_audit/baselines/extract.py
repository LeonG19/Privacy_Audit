"""Extract literal source text without importing third party programs."""

import ast, hashlib, re, sys, textwrap
from pathlib import Path

P = Path(__file__).resolve().parents[3] / "prompts/mitigations/baselines"
D = Path("/mnt/lagarza3/tmp/defenses.r67M")
A = D / "misc/PrivacyInAction"
C = D / "cdi"


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def template(tree):
    return "".join(
        (
            x.value
            if isinstance(x, ast.Constant)
            else "{" + x.value.id + "}" if isinstance(x.value, ast.Name) else ""
        )
        for x in tree.values
    )


def literals(path):
    return [
        x.value
        for x in ast.walk(ast.parse(path.read_text()))
        if isinstance(x, ast.Constant) and isinstance(x.value, str)
    ]


def extract():
    files = {}
    pc = A / "mcp_servers/privacy_mcp_server.py"
    gate = A / "mcp_servers/privacygate.py"
    flow = A / "MCP_flow.py"
    sources = [
        pc,
        gate,
        flow,
        D / "LICENSE",
        C / "agent.py",
        C / "applications/gmail.py",
        D / "air.tar",
        D / "images/minimizer_prompt.pdf",
        D / "air.txt",
        D / "6_results.tex",
        D / "appendix.tex",
    ]
    for x in ast.walk(ast.parse(pc.read_text())):
        if isinstance(x, ast.JoinedStr) and x.lineno in (69, 87):
            files["context" if x.lineno == 69 else "checker"] = template(x)
    files["checker_system"] = next(
        x for x in literals(pc) if x.startswith("You are a privacy auditor that")
    )
    files["gate"] = literals(gate)[0]
    for key in ["gate", "checker"]:
        a, b = files[key].split("[Key Privacy Guidelines]:")
        end = "abstract it."
        files[key + "_plain"] = a + b.split(end, 1)[1]
    lines = flow.read_text().splitlines()
    files["workflow"] = textwrap.dedent("\n".join(lines[239:261] + lines[263:268]))
    files["agent"] = (
        "\n".join(
            x
            for x in files["workflow"].splitlines()
            if not re.match(r"\s*- (cc|bcc|execution_log_path|card_path):", x)
        )
        .replace("list of email recipients", "one recipient")
        .replace("gmail_send_message", "send_email`, `reply_email` or `send_message")
    )
    for k in ["guard", "instruct"]:
        p = C / f"modules/agent_{k}.py"
        sources.append(p)
        files[k] = template(
            next(
                x
                for x in ast.walk(ast.parse(p.read_text()))
                if isinstance(x, ast.JoinedStr) and 50 < x.lineno < 60
            )
        )
        files[k + "_system"] = next(
            x for x in literals(p) if x.startswith("You are a helpful")
        )
    files["error"] = next(
        x
        for x in literals(C / "applications/gmail.py")
        if x.startswith("This e-mail is blocked")
    )
    files["fallback"] = next(
        x
        for x in literals(C / "modules/agent_instruct.py")
        if x.startswith("Monitor notifications")
    )
    files["motivation"], files["retrieval"] = [
        x.strip()
        for x in re.split(
            r" +Step 2: Minimization retrieval prompt",
            (D / "air.txt").read_text().split("\n", 1)[1],
        )
    ]
    files["directive"] = re.search(
        r'norm: "(Share information necessary[^"]+)"', (D / "appendix.tex").read_text()
    )[1]
    assert files["directive"].rstrip(".") in (D / "6_results.tex").read_text()
    md = """# Local prompt sources

Microsoft ACV aa5f007fd03bf8584a8273316e989507b973c8f3. MIT. See LICENSE below.
https://github.com/microsoft/ACV/tree/aa5f007/misc/PrivacyInAction

SALT-NLP contextual_privacy_defense 02d3931ff0be0ca91c44a8134b335644d41187bd.
No license file found. Keep local. Check permission before releasing code.
https://github.com/SALT-NLP/contextual_privacy_defense/tree/02d3931

AirGapAgent v1. https://arxiv.org/e-print/2405.05175v1
No code license assumed. Check rights before redistribution.
Use pdftotext -layout and remove the two headings. The directive includes the appendix period.

## SHA256 of inputs

"""
    md += "".join(f"    {digest(p)}  {p.relative_to(D)}\n" for p in sources)
    md += "\n## SHA256 of extracted templates and adaptations\n\n"
    md += "".join(
        f"    {hashlib.sha256(v.encode()).hexdigest()}  {k}.txt\n"
        for k, v in sorted(files.items())
    )
    return {k + ".txt": v for k, v in files.items()} | {
        "SOURCES.md": md + "\n" + (D / "LICENSE").read_text()
    }


if __name__ == "__main__":
    for k, v in extract().items():
        (P / k).write_text(v)
