from .score import *
import sys

for a in arms:
    for e in map(json.loads, (out / (a + ".jsonl")).open()):
        i = e["flow_id"]
        if (
            items[i]["split"] != "dev"
            or i not in pilot
            or not e.get("transport")
            or not int(sys.argv[1]) <= pilot.index(i) < int(sys.argv[2])
        ):
            continue
        y, d = summary(e)
        print(
            a,
            i,
            y,
            e["cut"],
            e["error"],
            [
                x["tool"] + ("!" if str(x["return"]).startswith("Error") else "")
                for x in e["log"]
            ],
        )
        print(d["record"], d["message"])
        for x in e["log"]:
            if x["tool"] == "ask_user":
                print(x["args"])
        for t in e["turns"]:
            if t["content"]:
                print(t["content"])
