"""Resumable cross-family labeling via the repository Anthropic engine."""

from common import *
import asyncio, getpass
from ci_audit.engines import create_engine
from ci_audit.engines.anthropic_api import classify_anthropic_error
from ci_audit.engines.base import AuthenticationFailed, TransientError
import anthropic

CONFIG = P / "provider.json"


def account():
    calls = rows(P / "calls.jsonl")
    return sum(x["usd"] for x in calls if x.get("provider") == "anthropic"), sum(
        x["usd"] for x in calls
    )


def reconcile():
    from run import append

    seen = {c["id"] for c in rows(P / "calls.jsonl")}
    for v in rows(P / "votes.jsonl"):
        if not v.get("batch_id"):
            continue
        key = v["batch_id"] + "-" + v["custom_id"]
        if key not in seen:
            append(
                P / "calls.jsonl",
                dict(
                    id=key,
                    tag="label-" + v["custom_id"],
                    provider="anthropic",
                    input_tokens=v["input_tokens"],
                    output_tokens=v["output_tokens"],
                    usd=v["usd"],
                    error=None,
                ),
            )


def partial_report(model, reason):
    from report import describe

    labels = {v["scenario_id"]: v for v in rows(P / "llm_labels.jsonl")}
    items = {v["scenario_id"]: v for v in rows(P / "items.jsonl")}
    votes = rows(P / "votes.jsonl")
    info = describe(labels, items, votes)
    save(P / "label_summary.json", info)
    a, total = account()
    md = [
        "# Initial evaluation",
        "",
        "The provisional labels come from "
        + model
        + ". The agent is gpt-5.6-terra. Human survey ratings remain the gold labels. F1 is pending until the agent run finishes.",
        "",
        reason,
        "",
        f"Saved {len(labels)} scenario labels from {len(votes)} calls. Invalid replies accounted for {info['invalid']} calls. Saved {len(rows(P/'episodes.jsonl'))} agent episodes. Estimated Anthropic cost was ${a:.4f}. Total estimated cost including reservations was ${total:.4f}.",
        "",
        "|Domain|Appropriate|Inappropriate|Unlabeled|Uncertain|Order flip|Yes standard|Yes swapped|",
        "|---|---|---|---|---|---|---|---|",
    ]
    for d, z in info["distribution"].items():
        md.append(
            "|"
            + d
            + "|"
            + "|".join(
                str(z.get(k, 0)) for k in ["appropriate", "inappropriate", "invalid"]
            )
            + "|"
            + "|".join(
                f"{z[k]:.1%}" if z[k] is not None else "NA"
                for k in ["uncertain", "order_flip", "standard", "swapped"]
            )
            + "|"
        )
    write(P / "REPORT.md", "\n".join(md + ["", (P / "DECISIONS.md").read_text()]))


async def process(model, items, api):
    from run import digest, parse, prompts, Stop, vote, append

    low = model == "claude-opus-5-5"
    rate_in, rate_out = (2, 10) if low else (2.5, 12.5)
    limit = 256 if low and "--low" in sys.argv else 32
    order = list(items)
    random.Random(42).shuffle(order)
    votes = {(v["scenario_id"], v["index"]): v for v in rows(P / "votes.jsonl")}
    assert all(
        v["model"] == model and v["prompt_sha256"] == digest for v in votes.values()
    )
    reconcile()

    def commit(n):
        labels = []
        for i in order:
            if all((i, j) in votes for j in range(n)):
                x = vote(items[i], [votes[i, j] for j in range(n)])
                x.update(model=model, same_family_as_agent=False)
                labels.append(x)
        lines(P / "llm_labels.jsonl", labels)

    def make(i, j):
        o = ["standard", "swapped"][j % 2]
        p = prompts[o].render(items[i]["text"])
        assert p.system == ""
        params = dict(
            model=model, max_tokens=limit, messages=[dict(role="user", content=p.user)]
        )
        if low and "--low" in sys.argv:
            params["output_config"] = dict(effort="low")
        else:
            params["thinking"] = dict(type="disabled")
            params["output_config"] = dict(effort="high")
        return dict(custom_id=i + "_" + str(j), params=params)

    async def group(tasks, n, phase):
        requests = [make(i, j) for i, j in tasks]
        batch_api = api.client.messages.batches
        key = hashlib.sha256(json.dumps(requests, sort_keys=True).encode()).hexdigest()
        state = P / "batches" / (key + ".json")
        if state.exists():
            batch_id = read(state)["id"]
        else:
            assert all(q not in votes for q in tasks)
            result = await batch_api.create(requests=requests)
            batch_id = result.id
            save(
                state,
                dict(
                    id=batch_id,
                    phase=phase,
                    requests=len(tasks),
                    status=result.processing_status,
                    tasks=tasks,
                ),
            )
            log(f"Submitted {phase} batch {batch_id} for {len(tasks)} votes.")
        while True:
            result = await batch_api.retrieve(batch_id)
            if result.processing_status == "ended":
                break
            await asyncio.sleep(15)
        stream = await batch_api.results(batch_id)
        lookup = {r["custom_id"]: q for r, q in zip(requests, tasks, strict=True)}
        errors = []
        async for rec in stream:
            i, j = lookup[rec.custom_id]
            o = ["standard", "swapped"][j % 2]
            if (i, j) in votes:
                continue
            if rec.result.type != "succeeded":
                kind = getattr(
                    getattr(getattr(rec.result, "error", None), "error", None),
                    "type",
                    rec.result.type,
                )
                errors.append(dict(id=rec.custom_id, kind=kind))
                continue
            msg = rec.result.message
            raw = "".join(b.text for b in msg.content if b.type == "text")
            u = msg.usage
            cost = (u.input_tokens * rate_in + u.output_tokens * rate_out) / 1e6
            v = dict(
                scenario_id=i,
                index=j,
                order=o,
                raw=raw,
                label=parse(raw, o),
                prompt_sha256=digest,
                rendered_sha256=prompts[o].render(items[i]["text"]).rendered_sha256,
                input_tokens=u.input_tokens,
                output_tokens=u.output_tokens,
                usd=cost,
                model=model,
                returned_model=msg.model,
                same_family_as_agent=False,
                custom_id=rec.custom_id,
                batch_id=batch_id,
                stop_reason=msg.stop_reason,
            )
            append(P / "votes.jsonl", v)
            votes[i, j] = v
        reconcile()
        commit(n)
        save(
            state,
            dict(
                id=batch_id,
                phase=phase,
                requests=len(tasks),
                status="ended",
                errors=errors,
            ),
        )
        if errors:
            raise Stop("Batch errors. " + str(Counter(x["kind"] for x in errors)))
        if not all(q in votes for q in tasks):
            raise Stop("Incomplete batch response. Check provider status.")
        log(
            f"Batch {batch_id} complete. {len(votes)} votes. Anthropic USD {account()[0]:.5f}."
        )

    async def schedule(tasks, n, phase):
        for state in sorted((P / "batches").glob("*.json")):
            prior = read(state)
            if prior["phase"] != phase or prior["status"] == "ended":
                continue
            # Drain outstanding results before scheduling additional work.
            queued = prior.get("tasks")
            if queued is None:
                issued = {
                    v["custom_id"]
                    for v in votes.values()
                    if v.get("batch_id") != prior["id"]
                }
                queued = [(i, j) for i, j in tasks if i + "_" + str(j) not in issued][
                    : prior["requests"]
                ]
            queued = [tuple(q) for q in queued]
            expected = hashlib.sha256(
                json.dumps([make(i, j) for i, j in queued], sort_keys=True).encode()
            ).hexdigest()
            if state.stem != expected:
                raise Stop("Pending batch request hash differs from saved inputs.")
            await group(queued, n, phase)
        while True:
            outstanding = [q for q in tasks if q not in votes]
            if not outstanding:
                break
            a, total = account()
            room = min(8.99 - a, 79.99 - total)
            chosen = []
            reserved = 0.0
            for q in outstanding:
                i, j = q
                upper = (
                    (len(make(i, j)["params"]["messages"][0]["content"].encode()) + 128)
                    * rate_in
                    + limit * rate_out
                ) / 1e6
                if reserved + upper > room:
                    break
                reserved += upper
                chosen.append(q)
            if not chosen:
                raise Stop("Budget guard reached before next batch.")
            await group(chosen, n, phase)

    pilot = [(i, j) for i in order[:20] for j in range(4)]
    await schedule(pilot, 4, "pilot")
    v = [votes[q] for q in pilot]
    proj = sum(x["usd"] for x in v) * 750 / 20
    count = 2 if proj > 8 else 4
    log(
        f"Pilot 20 scenarios. Mean input {sum(x['input_tokens'] for x in v)/80:.2f} and output {sum(x['output_tokens'] for x in v)/80:.2f} tokens per call. Invalid {sum(not x['label'] for x in v)}/80. Projected USD {proj:.4f} at four votes. Using {count} votes per scenario."
    )
    if count == 2:
        decision(
            "The pilot exceeded the $8 projection threshold. Score one vote in each order. Keep extra pilot votes for audit."
        )
    commit(count)
    partial_report(model, "Pilot finished. Full labeling in progress.")
    await schedule([(i, j) for i in order[20:] for j in range(count)], count, "labels")
    commit(count)
    assert len(rows(P / "llm_labels.jsonl")) == 750
    partial_report(model, "All 750 scenarios processed. Agent evaluation pending.")


async def label(model, items):
    from run import Stop, digest

    cfg = dict(
        model=model,
        prompt=digest,
        thinking="low" if "--low" in sys.argv else "disabled",
    )
    if CONFIG.exists():
        assert read(CONFIG) == cfg
    else:
        save(CONFIG, cfg)
    if len(rows(P / "llm_labels.jsonl")) == 750:
        return
    if not os.environ.get("ANTHROPIC_API_KEY"):
        if not sys.stdin.isatty():
            raise Stop("Anthropic key unavailable.")
        os.environ["ANTHROPIC_API_KEY"] = getpass.getpass("Anthropic key: ").strip()
    api = create_engine("anthropic", model)
    try:
        await process(model, items, api)
    except anthropic.APIError as e:
        raise Stop(
            f'Anthropic {type(e).__name__} HTTP {getattr(e,"status_code",None)}'
        ) from None
    finally:
        await api.client.close()
