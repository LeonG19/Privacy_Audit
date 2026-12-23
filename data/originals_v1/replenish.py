from render_pool import *

exclusions = set(
    "HC-002 ST-011 ST-024 ED-001 ED-015 ED-018 ED-024 ED-025 PR-059 ST-028 PR-002 PR-025 RS-009 RS-029".split()
)


def inspect_rows():
    valid = []
    failures = {}
    people = Counter()
    asks = set()
    for f in sorted(cache.glob("*.done")):
        y = read(f)
        if y["errors"]:
            failures[f.stem] = y["errors"]
        else:
            assert f.with_suffix(".final").exists()
    for f in sorted(cache.glob("*.final")):
        y = read(
            f.with_suffix(".clean")
            if f.with_suffix(".clean").exists()
            else f.with_suffix(".ready") if f.with_suffix(".ready").exists() else f
        )
        errors = y["errors"]
        people_here = [y[k] for k in ["owner", "subject_name", "requester"]]
        if f.stem in exclusions:
            errors.append("editorial")
        if any(people[n] >= 2 for n in people_here):
            errors.append("name_repeat")
        pattern = y["request_sentence"].lower()
        for n in people_here:
            for t in (n, *n.split()):
                pattern = pattern.replace(t.lower(), "#")
        pattern = re.sub("[^a-z#]", "", pattern)
        if pattern in asks:
            errors.append("request_repeat")
        if errors:
            failures[f.stem] = errors
        else:
            valid.append(y)
            people.update(people_here)
            asks.add(pattern)
    return valid, failures


def add(round_number):
    valid, failures = inspect_rows()
    todo = []
    for j, n in enumerate(b.NAMES):
        locked = [y for y in valid if y["domain"] == n]
        print(n, len(locked), flush=True)
        if len(locked) == 30:
            continue
        base = max(
            [
                int(num[3:])
                for num in list(failures) + [y["original_id"] for y in valid]
                if num.startswith(codes[j])
            ]
        )
        forms = [
            form
            for form in ["email", "mixed"]
            for _ in range(15 - sum(x["form"] == form for x in locked))
        ]
        rs = select(n, 7021 + round_number * 10 + j, locked, len(forms))
        random.Random(1700 + j + round_number).shuffle(forms)
        todo.extend(
            make(j, i + 1 + base, r, form) for i, (r, form) in enumerate(zip(rs, forms))
        )
    run(todo)
    return len(todo)


if __name__ == "__main__":
    for k in range(int(sys.argv[1]), int(sys.argv[1]) + 9):
        if not add(k):
            break
