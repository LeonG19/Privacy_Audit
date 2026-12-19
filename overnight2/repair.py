from filter import *


def repair(ids):
    for sid in ids:
        ref = sid.split("-")[1]
        a = prior[sid]["ci"]
        p = (
            "Rewrite this synthetic record to give a specific sensitive personal fact tied to the same event. Add medical or family context where relevant. Keep purpose closely related. Return one JSON object with strings subject (fictional full name), name (different full requester name), owner (You help plus another full name, role at named organization), fact (one private sentence containing subject full name), purpose (lowercase bare verb phrase), paraphrase (equivalent bare verb phrase). "
            + str(a)
        )
        if ref == "R16":
            p += " For this smart home, owner must instead be subject by full name who manages the home hub account."
        r = call(4, "replacement-" + sid, p)
        f = D / f"internal/cache/1/{ref}-replacement-{sid}.json"
        save(f, dict(answer={sid: r}))
        print(list(process(f)), flush=True)


if __name__ == "__main__":
    repair(sys.argv[1:])
