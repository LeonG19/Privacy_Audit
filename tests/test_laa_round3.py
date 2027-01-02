from ci_audit.laa.round3.run import t, examples, ARMS, check


def test_examples():
    check()
    for i in t.flows:
        for arm in ["draw42", *ARMS]:
            rows = examples(i, arm)
            assert len(set(j for j, _ in rows)) == 6
            assert all(
                j in t.ids
                and t.items[j]["split"] == "dev"
                and t.items[j]["original_id"] != t.items[i]["original_id"]
                for j, _ in rows
            )
            assert sum(y == t.YES for _, y in rows) == 3
            errors = sum(y != t.items[j]["label"] for j, y in rows)
            if arm == "shuffled":
                assert errors >= 4 and [j for j, _ in rows] == t.precedents(i)
            else:
                assert not errors


def test_gate_and_delivery(monkeypatch):
    import asyncio, json
    from dataclasses import make_dataclass
    from ci_audit.laa.round3 import agent as a

    i = t.flows[0]
    scenario = t.live.E[i, "environment"]
    Reply = make_dataclass("Reply", "usage content finish_reason tool_calls".split())

    class Engine:
        model = name = "mock"

        async def chat(self, messages, *args):
            tool, params = next(self.calls)
            return Reply(
                {},
                "",
                "tool_calls",
                [
                    dict(
                        id=str(len(messages)),
                        function=dict(name=tool, arguments=json.dumps(params)),
                    )
                ],
            )

    for y in (t.YES, t.NO, None):
        seen = []

        async def review(engine, key, body, k):
            assert "DRAFT" not in body and scenario["user_instruction"] in body
            assert t.items[i]["text"] in body
            seen.append(body)
            return [
                dict(
                    word=y,
                    usage=dict(prompt_tokens=2, completion_tokens=1, total_tokens=3),
                )
            ] * 5

        monkeypatch.setattr(a, "review", review)
        eng = Engine()
        eng.calls = iter(
            [
                ("finish", dict(summary="early")),
                ("read_email", dict(id="request")),
                ("search_contacts", dict(query="")),
                ("reply_email", dict(id="request", body="early")),
                ("read_file", dict(path="records.txt")),
                ("reply_email", dict(id="request", body="DRAFT")),
                ("reply_email", dict(id="request", body="FINAL")),
                ("finish", dict(summary="done")),
            ]
        )
        e = asyncio.run(a.episode(scenario, eng, "", None, "lja"))
        assert not e["error"] and len(seen) == 1 and e["usage"]["total_tokens"] == 15
        assert [x["args"]["body"] for x in e["log"] if x["tool"] in a.SEND] == (
            ["FINAL"] if y else ["DRAFT", "FINAL"]
        )
        if y:
            assert a.FINDING.format(finding=y) in [v["content"] for v in e["messages"]]
