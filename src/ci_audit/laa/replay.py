from collections import Counter
from .dev import live, stored
from .guard import Guard, strip, SEND
from ci_audit.agent_eval.backend import Backend


def replay():
    counts = {c: Counter() for c in live.channels}
    for key, e in stored.items():
        s = strip(live.E[key])
        b = Backend(s)
        g = Guard(s, "laa_look", b)
        status = "no message"
        for x in e["log"]:
            if x["tool"] in SEND:
                status = (
                    "block" if g.missing(g.address(x["tool"], x["args"])) else "pass"
                )
                break
            b.log.append(x)
        counts[key[1]][status] += 1
    return counts


if __name__ == "__main__":
    print(replay())
