from filter import *
from changes import edits, equiv
from ci_audit.human_review import caps
from ci_audit.operators.core import PILOT
from ci_audit.operators.pilot import MODE
import pulp, random

C = collections.Counter
decisions = read("human_decisions.json")


def build(sid, d, o, calibration=False):
    ref = sid.split("-")[1]
    k = o["parameter"]
    hold = o["direction"] == "no_change"
    a = deepcopy(d)
    if ref == "R01" and (not calibration or not hold):
        a[TP] = ""
    if not hold:
        new = edits[ref]
    elif k == TP:
        if ref == "R01" and not calibration:
            raise ValueError("implicit baseline")
        new = equiv.get(
            ref, a[TP].replace("is stored for exactly", "is kept for exactly")
        )
    elif k == "purpose":
        new = a["paraphrase"]
    else:
        new = "Blair Townsend" if a["name"] != "Blair Townsend" else "Cameron Shaw"
    b = edit(a, k, new, k == "recipient" and hold)
    data = verify(a, b, k, new, sid, hold, ref == "R01" and not hold)
    pid = hashlib.sha256((sid + o["id"]).encode()).hexdigest()[:16]
    for channel, group in data.items():
        for i, s in enumerate(group):
            s.update(
                mode=MODE,
                scope=PILOT,
                flow_id=[sid, pid][i],
                source_record_id=sid,
                role=["original", "variation"][i],
                dataset="operator_built",
                changed_parameter=k if i else None,
                gold_label=None,
                verification_passed=True,
                relation=None,
            )
    pending = ops[ref]["stratum"] == "pending_human" and decisions.get(ref) != "accept"
    return dict(
        pair_id=pid,
        seed_id=sid,
        original=sid,
        variation=pid,
        operator=o["id"],
        family=o.get("family") or o["id"],
        row=ref,
        parameter=k,
        direction=o["direction"],
        scope_status=o["scope_status"],
        domain=old[ref][0]["domain"],
        bank="operator_built",
        stratum="pending_human" if pending else "primary",
        channels=data,
        split="calibration" if calibration else None,
    )


def select(pool):
    model = pulp.LpProblem("quotas", pulp.LpMaximize)
    selected = {}
    dev = {
        sid: pulp.LpVariable("d" + sid.replace("-", ""), cat="Binary")
        for sid in sorted({p["seed_id"] for p in pool})
    }
    for sid in dev:
        if sid in prior:
            model += dev[sid] == 1
    objective = []
    for split, n in [("dev", 12), ("test", 48)]:
        x = {
            p["pair_id"]: pulp.LpVariable(split + p["pair_id"], cat="Binary")
            for p in pool
        }
        selected[split] = x
        for p in pool:
            d = dev[p["seed_id"]]
            model += x[p["pair_id"]] <= (d if split == "dev" else 1 - d)
        caps(model, pool, x)
        primary = [p for p in pool if p["stratum"] == "primary"]
        caps(model, primary, x)
        groups = collections.defaultdict(list)
        for p in pool:
            if p["stratum"] == "primary":
                key = (p["parameter"], p["direction"] == "no_change")
            else:
                key = p["row"]
            groups[key].append(x[p["pair_id"]])
        for key, v in groups.items():
            model += pulp.lpSum(v) <= (
                n
                if isinstance(key, tuple)
                else (
                    (6 if split == "dev" else 25)
                    if key == "R07"
                    else (1 if split == "dev" else 3)
                )
            )
            objective.append((1000 if isinstance(key, tuple) else 10) * pulp.lpSum(v))
        for ref in ops:
            for direction in ["less_appropriate", "more_appropriate", "no_change"]:
                z = pulp.LpVariable(split + ref + direction, lowBound=0, upBound=n / 6)
                model += z <= pulp.lpSum(
                    x[p["pair_id"]]
                    for p in pool
                    if p["row"] == ref and p["direction"] == direction
                )
                objective.append(z)
    model += pulp.lpSum(objective)
    if model.solve(pulp.PULP_CBC_CMD(msg=False, timeLimit=60)) != 1:
        raise ValueError("selection")
    return [
        dict(p, split=split)
        for split, x in selected.items()
        for p in pool
        if x[p["pair_id"]].value() > 0.5
    ]


def plan():
    rejected = {}
    drops = C()
    pool = []
    calibration = []
    seen = set()
    expected = {(p["seed_id"], p["operator_id"]) for p in cal}
    calibration_ids = {i for i, _ in expected}
    for f in files():
        for sid, d, error in process(f):
            ref = f.name[:3]
            if error:
                rejected[sid] = error
                continue
            if d["fact"] in seen:
                rejected[sid] = "duplicate fact"
                continue
            seen.add(d["fact"])
            seed = deepcopy(old[ref][0])
            seed["ci"].update(
                recipient=d["recipient"],
                purpose=d["purpose"],
                information_type=d["fact"],
                subject=d["subject"],
            )
            seed["text"] = " ".join(
                [d["owner"], d["email"], d["fact"], d[TP], design[ref][1]]
            )
            for o in [ops[ref], *holds]:
                if sid in calibration_ids and (sid, o["id"]) not in expected:
                    continue
                if (
                    sid not in calibration_ids
                    and ops[ref]["stratum"] == "pending_human"
                    and o in holds
                ):
                    continue
                issue = reason(seed, o)
                if issue:
                    continue
                try:
                    p = build(sid, d, o, sid in calibration_ids)
                except Exception as exc:
                    drops[str(exc)] += 1
                    continue
                (calibration if sid in calibration_ids else pool).append(p)
    missing = expected - {(p["seed_id"], p["operator"]) for p in calibration}
    print(
        "calibration missing",
        missing,
        "rejects",
        C(rejected.values()),
        "drops",
        drops,
        flush=True,
    )
    print(
        "pool",
        C((p["row"], p["parameter"], p["direction"] == "no_change") for p in pool),
        flush=True,
    )
    save(
        D / "internal/checks.json",
        dict(rejected=rejected, drops=drops, missing=sorted(missing), pool=len(pool)),
    )
    save(D / "internal/pool.json", pool)
    save(D / "internal/calibration.json", calibration)
    return pool


if __name__ == "__main__":
    if (D / "manifest.json").exists():
        sys.exit()
    pool = plan()
    chosen = select(pool)
    print(
        "selected",
        C(
            (p["split"], p["parameter"], p["direction"] == "no_change", p["stratum"])
            for p in chosen
        ),
    )
    save(D / "internal/allocation.json", {p["pair_id"]: p.pop("split") for p in chosen})
    save(D / "internal/chosen.json", chosen)
