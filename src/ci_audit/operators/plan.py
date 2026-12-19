from collections import defaultdict, Counter
from copy import deepcopy
import random, math, re
import pulp as lp
from pathlib import Path
import yaml
from .core import (
    PILOT,
    PILOT_PARAMETERS,
    S,
    F,
    O,
    read,
    rows,
    lines,
    write_json_atomic,
    sha256_file,
    digest,
    dump,
    sources,
)
from .review import validate, verify
from .theory import guarded
from .pilot import STATUS, MODE, JUDGES


def lookup(terms, k, value):
    if k == "transmission_principle":
        sub = value.split("=")[0]
        t = terms[k].get(sub, "unknown")
        return sub + "=" + t if t != "unknown" else t
    return terms.get(k, "unknown")


def reason(r, o):
    k = o["parameter"]
    terms = r["terms"]
    a = o["change"]["from"]
    b = o["change"]["to"]
    if b == "emergency=yes" and re.search(
        r"\b(?:intelligence|NSA|CIA|GCHQ)\b",
        str(r.get("ci", {}).get("recipient", ""))
        + " "
        + str(r.get("fields", {}).get("recipient", {}).get("span", "")),
        re.I,
    ):
        return "guard"
    if r["domain"] not in o["scope_domains"]:
        return "scope"
    if (
        k in ("recipient", "purpose")
        and o["status"] != "test_only"
        and (
            "chatbot" in terms.values()
            or r["domain"] == "Technology services"
            or "chatbot" in r["text"].lower()
        )
        and "Technology services" not in sources()[o["source_id"]]["domains"]
    ):
        return "guard"
    if o.get("status") == STATUS:
        context = " ".join(
            str(x or "") for x in [r.get("text"), *r.get("ci", {}).values()]
        )
        if o["source_id"].startswith("ada_") and not (
            r["domain"] == "Workplace"
            and terms.get("information_type") == "health"
            and re.search(
                r"\b(employer|employee|employment|boss|manager|supervisor|HR)\b",
                context,
                re.I,
            )
            and re.search(
                r"\b(accommodations?|medical (?:file|record|examination|restriction)s?|occupational health|work restrictions?|fitness for duty)\b",
                context,
                re.I,
            )
        ):
            return "outside employer medical information"
        if o["source_id"] == "tran2025" and not (
            "chatbot" in terms.values()
            or re.search(r"\b(chatbot|chatgpt)\b", context, re.I)
        ):
            return "outside chatbot setting"
        for quote in o.get("guard_from_llm_quote", []):
            if quote.casefold() in context.casefold():
                return "guard_from_llm_quote"
    old = lookup(terms, k, a)
    if old == "unknown":
        return "unknown term"
    if a not in ("*", old) or old == b:
        return "precondition"
    for field in ("preconditions", "guards"):
        for name, v in o[field].items():
            t = lookup(terms, name, v)
            if t == "unknown":
                return "unknown term"
            if (t == v) == (field == "guards"):
                return field[:-1]
    if (
        o["evidence_type"] == "theory"
        and k == "transmission_principle"
        and not (
            r["ci"].get(k) or terms[k].get("condition_text", "unknown") != "unknown"
        )
    ):
        return "no explicit condition"
    if o["evidence_type"] == "theory" and guarded(r):
        return "role exception"
    return ""


def select(seeds, opts, cfg):
    problem = lp.LpProblem("coverage", lp.LpMaximize)
    byparam = defaultdict(list)
    byop = defaultdict(list)
    bydomain = defaultdict(list)
    chosen = []
    preferred = []
    holds = defaultdict(list)
    hold_instances = defaultdict(list)
    flips = []
    choices = []
    for i, r in enumerate(seeds):
        seed = lp.LpVariable(f"s{i}", cat="Binary")
        chosen.append(seed)
        bydomain[r["domain"]].append(seed)
        params = []
        for k in cfg["parameters"]:
            group = defaultdict(list)
            for o in opts[r["seed_id"]]:
                if o["parameter"] != k:
                    continue
                x = lp.LpVariable(f"x{len(choices)}", cat="Binary")
                choices.append((x, r, o))
                if o["direction"] == "no_change":
                    holds[k].append(x)
                    hold_instances[o["id"], k].append(x)
                else:
                    byop[o.get("family", o["id"]), k].append(x)
                byparam[k].append(x)
                group[o["direction"] == "no_change"].append(x)
                if o["direction"] == "more_appropriate":
                    flips.append(x)
                    if r.get("base_label") in ("inappropriate", None):
                        preferred.append(x)
            active = lp.LpVariable(f"y{i}_{k}", cat="Binary")
            params.append(active)
            for hold in (False, True):
                problem += lp.lpSum(group[hold]) == active
        problem += lp.lpSum(params) == cfg["per_seed"] * seed
    total = lp.lpSum(chosen)
    problem += total <= math.ceil(cfg["target"] * (1 + cfg["overbuild"]))
    for g in bydomain.values():
        problem += lp.lpSum(g) <= cfg["domain_cap"] * total
    for (_, k), g in byop.items():
        problem += lp.lpSum(g) <= cfg["operator_cap"] * lp.lpSum(byparam[k])
    for (_, k), g in hold_instances.items():
        problem += lp.lpSum(g) <= cfg["hold_cap"] * lp.lpSum(holds[k])
    gap = lp.LpVariable("imbalance", lowBound=0)
    diff = 2 * lp.lpSum(flips) - cfg["per_seed"] * total
    problem += gap >= diff
    problem += gap >= -diff
    rng = random.Random(cfg["seed"])
    # First maximize complete seeds. Then minimize shortfall against the
    # per-parameter target before balancing direction and label preference.
    solver = lp.PULP_CBC_CMD(msg=False)

    def optimize(expression):
        problem.setObjective(expression)
        if problem.solve(solver) != 1:
            raise ValueError("Planner solver failed")
        return round(lp.value(expression) or 0)

    if not choices:
        return []
    optimum = optimize(total)
    problem += total == optimum
    covered = []
    for k in cfg["parameters"]:
        target = lp.LpVariable("coverage_" + k, lowBound=0, upBound=50)
        problem += target <= lp.lpSum(holds[k])
        covered.append(target)
    coverage = lp.lpSum(covered)
    count = optimize(coverage)
    problem += coverage == count
    bound = len(seeds) * cfg["per_seed"] + 2
    problem.setObjective(
        -bound * gap
        + lp.lpSum(preferred)
        + lp.lpSum(rng.random() * x for x, _, _ in choices) / (1 + len(choices))
    )
    if problem.solve(lp.PULP_CBC_CMD(msg=False)) != 1:
        raise ValueError("Planner solver failed")
    return [(r, o) for x, r, o in choices if x.value() > 0.5]


def load_ops(path):
    ops = read(path)
    test = bool(ops) and all(x["status"] == "test_only" for x in ops)
    if not test:
        m = read(path.with_suffix(".manifest.json"))
        if m.get("mode") == MODE and m.get("judges") != JUDGES:
            raise ValueError("Wrong judges")
        required = (
            STATUS
            if m.get("mode") == MODE
            else (
                "accepted_provisional"
                if m.get("mode") == "PROVISIONAL v0.1"
                else "accepted"
            )
        )
        if (
            not ops
            or any(x["status"] != required for x in ops)
            or (
                required in ("accepted_provisional", STATUS)
                and (
                    m.get("scope") != PILOT
                    or any(
                        x.get("scope") != PILOT
                        or x["parameter"] not in PILOT_PARAMETERS
                        for x in ops
                    )
                )
            )
            or m["sha256"] != sha256_file(path)
            or m["vocab_sha256"] != sha256_file(O / "vocab.yaml")
        ):
            raise ValueError("Invalid freeze")
    if len({o["id"] for o in ops}) != len(ops):
        raise ValueError("Duplicate operator")
    for o in ops:
        validate(o)
    return ops, test


def plan(args):
    path = args.operators
    ops, test = load_ops(path)
    h = sha256_file(path)
    include = getattr(args, "include_theory", False)
    if include:
        if not test or args.smoke:
            raise ValueError(
                "Candidate coverage requires test operators and production caps"
            )
        extra = O / "candidates/theory.jsonl"
        added = rows(extra)
        if not added:
            raise ValueError("No theory candidates")
        for op in added:
            validate(op)
            if (
                op["status"] != "candidate"
                or op["evidence_type"] != "theory"
                or not verify(op)
            ):
                raise ValueError("Invalid theory candidate")
        ops += added
        if len({o["id"] for o in ops}) != len(ops):
            raise ValueError("Duplicate operator")
        h = digest([h, sha256_file(extra)])
    cfg = yaml.safe_load(Path("config/dataset_v1.yaml").read_text())
    if args.smoke:
        if not test:
            raise ValueError("Smoke config requires fixtures")
        cfg.update(yaml.safe_load(Path("config/dataset_smoke.yaml").read_text()))
    if set(cfg["parameters"]) != set(PILOT_PARAMETERS):
        raise ValueError("Unexpected pilot scope")
    ops = [o for o in ops if o["parameter"] in PILOT_PARAMETERS]
    if not ops:
        raise ValueError("No operators in pilot scope")
    folder = F / args.run
    src = (S if ops[0]["status"] == STATUS else S / args.run) / "normalized.jsonl"
    if include:
        folder = folder / "theory_coverage"
    if not test and read(src.parent / "manifest.json")["engine"] == "mock":
        raise ValueError("Mock normalization")
    seeds = [x for x in rows(src) if args.split == "all" or x["split"] == args.split]
    opts = defaultdict(list)
    missing = {}
    eligible = {
        k: {v: set() for v in sorted({o[k] for o in ops})}
        for k in ("parameter", "direction", "id")
    }
    for k in cfg["parameters"]:
        eligible["parameter"].setdefault(k, set())
    for r in seeds:
        failed = Counter()
        i = r["seed_id"]
        for o in ops:
            why = reason(r, o)
            if why:
                failed[why] += 1
                continue
            opts[i].append(o)
            for k in eligible:
                eligible[k][o[k]].add(i)
        if not opts[i]:
            missing[i] = failed
    chosen = select(seeds, opts, cfg)
    sensitivity = None
    if include:
        reduced = {
            i: [
                o
                for o in group
                if o["direction"] != "no_change" or o["evidence_type"] == "theory"
            ]
            for i, group in opts.items()
        }
        alternate = select(seeds, reduced, cfg)
        sensitivity = len({r["seed_id"] for r, o in alternate})
    stamp = dict(
        scope=PILOT,
        mode=(
            "TEST ONLY"
            if test
            else (
                MODE
                if ops[0]["status"] == STATUS
                else (
                    "PROVISIONAL v0.1"
                    if ops[0]["status"] == "accepted_provisional"
                    else "FROZEN"
                )
            )
        ),
        operators_sha256=h,
    )
    out = []
    for r, o in chosen:
        k = o["parameter"]
        new = deepcopy(r["terms"])
        a = lookup(new, k, o["change"]["from"])
        b = o["change"]["to"]
        if o["evidence_type"] == "theory":
            # Role and purpose category stay fixed. Only the realization changes.
            pass
        elif k == "transmission_principle":
            sub, val = b.split("=", 1)
            new[k][sub] = val
        else:
            new[k] = b
        out.append(
            dict(
                **stamp,
                pair_id=digest([r["seed_id"], o["id"]])[:20],
                seed_id=r["seed_id"],
                operator_id=o["id"],
                scope_status=o.get("scope_status", "within_source"),
                domain=r["domain"],
                operator_family=o.get("family", o["id"]),
                base_label=r.get("base_label"),
                realization=b if o["evidence_type"] == "theory" else None,
                parameter=k,
                old_term=a,
                new_term=a if o["evidence_type"] == "theory" else b,
                predicted_direction=o["direction"],
                new_tuple=new,
            )
        )
    lines(folder / "plan.jsonl", out)
    counts = {k: {v: len(x) for v, x in g.items()} for k, g in eligible.items()}
    n = len({x["seed_id"] for x in out})
    dirs = Counter(x["predicted_direction"] for x in out)
    complete = {
        k: sum(
            {
                o["direction"] == "no_change"
                for o in opts[r["seed_id"]]
                if o["parameter"] == k
            }
            == {False, True}
            for r in seeds
        )
        for k in cfg["parameters"]
    }
    bottleneck = [k for k, v in complete.items() if v == min(complete.values())]
    breakdown = {
        k: dict(
            flip=sum(
                x["parameter"] == k and x["predicted_direction"] != "no_change"
                for x in out
            ),
            hold=sum(
                x["parameter"] == k and x["predicted_direction"] == "no_change"
                for x in out
            ),
        )
        for k in cfg["parameters"]
    }
    m = dict(
        **stamp,
        breakdown=breakdown,
        model="gpt-4.1",
        temperature=0,
        planner="deterministic",
        theory_holds_only_seeds=sensitivity,
        plan_sha256=sha256_file(folder / "plan.jsonl"),
        config=cfg,
        includes_candidates=include,
        operator_counts=Counter(x["operator_id"] for x in out),
        labels=Counter(
            x["base_label"] or "unlabeled"
            for x in out
            if x["predicted_direction"] == "more_appropriate"
        ),
        domains=Counter(r["domain"] for r, o in chosen),
        eligible=counts,
        no_operator=missing,
        complete=complete,
        planned=n,
        pairs=len(out),
        directions=dirs,
        bottleneck=bottleneck,
        targets={str(t): n >= t for t in [100, 150]},
        input_sha256=sha256_file(src),
    )
    write_json_atomic(folder / "coverage.json", m)
    report = [
        PILOT,
        f"# Coverage ({stamp['mode']})",
        f"Selected {n} of {len(seeds)} seeds for {len(out)} pairs. Flip family cap {cfg['operator_cap']:.0%} of parameter pairs. Hold instance cap {cfg['hold_cap']:.0%} of parameter holds. Domain cap {cfg['domain_cap']:.0%}.",
        f"100 seeds {'reachable' if n>=100 else 'out of reach'}. 150 seeds {'reachable' if n>=150 else 'out of reach'}.",
        "Fewest seeds with both a flip and hold for " + ", ".join(bottleneck) + ".",
        "| Parameter | Flips | Holds | Target met |\n|---|---:|---:|---|\n"
        + "\n".join(
            f"| {k} | {v['flip']} | {v['hold']} | {'Yes' if min(v.values())>=50 else 'No'} |"
            for k, v in breakdown.items()
        ),
        "Selected directions " + dump(dirs),
        "Seeds with a flip and hold available before caps " + dump(complete),
        "Selected pairs by parameter " + dump(Counter(x["parameter"] for x in out)),
        "Selected holds by operator "
        + dump(
            Counter(
                x["operator_id"] for x in out if x["predicted_direction"] == "no_change"
            )
        ),
    ]
    if include:
        report.append(
            f"Retaining the fixture flips but removing both fixture holds leaves {sensitivity} complete seeds."
        )
    for k, g in counts.items():
        report += [
            "## Eligible seeds by " + k,
            "\n".join(f"- {v}  {c}" for v, c in g.items()),
        ]
    report += [
        "## Seeds without an eligible operator",
        "\n".join(f"- {i}  {dump(c)}" for i, c in missing.items()) or "None.",
    ]
    (folder / "coverage.md").write_text("\n\n".join(report) + "\n")
    print(PILOT, report[2], sep="\n")
