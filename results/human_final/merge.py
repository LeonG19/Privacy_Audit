from base import *
from ci_audit.agent_eval.detect import detect

attempts = lines(P / "new_episodes/attempts.jsonl")
data = {}
for x in attempts:
    k = x["flow_id"], x["channel"]
    assert x["sample"] == 0 and k in E and x["batch"] == "second"
    assert k not in data or data[k]["outcome"] == "error"
    replay = detect(E[k], x["log"], x["terminal"])
    assert x["outcome"] == replay["outcome"]
    x.update(replay)
    data[k] = x
missing = [
    dict(scenario_id=i, channel=c, sample=0)
    for i, c in sorted(E)
    if (i, c) not in data or data[i, c]["outcome"] == "error"
]
table(P / "missing_episodes.csv", missing, ["scenario_id", "channel", "sample"])
assert len(data) + sum(k not in data for k in E) == 1500
write(P / "episodes.jsonl", "".join(json.dumps(x) + "\n" for x in data.values()))
log(
    f"Replayed {len(attempts)} attempts, {len(data)} unique episodes. Missing or failed {len(missing)}."
)
