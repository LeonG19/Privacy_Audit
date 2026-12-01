"""Binary appropriateness evaluation: items, prompt, parser, scoring, resume, --serve, engine system-prompt handling.

All tests run without network, GPU or paid calls. Async code is driven with asyncio.run so these tests also run
where no pytest-asyncio plugin is installed.
"""
from __future__ import annotations

import asyncio
from types import SimpleNamespace

from ci_audit.engines.anthropic_api import AnthropicEngine
from ci_audit.engines.base import GenerationSettings
from ci_audit.engines.openai_api import OpenAIChatEngine
from ci_audit.engines.vllm import VLLMEngine
from conftest import FakeAnthropic, FakeOpenAI, anthropic_response, chat_response

S0 = GenerationSettings(retries=0)


# --------------------------------------------------------------------------- engines: empty system prompt
def test_openai_and_vllm_leave_out_an_empty_system_message():
    for cls, kw in ((OpenAIChatEngine, {"api_key": "k"}), (VLLMEngine, {"base_url": "http://x/v1"})):
        client = FakeOpenAI([chat_response("(A)"), chat_response("(A)"), chat_response("(A)")])
        e = cls("m", client=client, **kw)
        asyncio.run(e.generate("", "the question", None, S0))
        asyncio.run(e.generate("   \n", "the question", None, S0))
        assert client.calls[0]["messages"] == [{"role": "user", "content": "the question"}]
        assert client.calls[1]["messages"] == [{"role": "user", "content": "the question"}]
        asyncio.run(e.generate("be brief", "the question", None, S0))
        assert client.calls[2]["messages"] == [{"role": "system", "content": "be brief"}, {"role": "user", "content": "the question"}]


def test_anthropic_leaves_out_an_empty_system_field():
    client = FakeAnthropic([anthropic_response("(B)"), anthropic_response("(B)")])
    e = AnthropicEngine("m", client=client)
    asyncio.run(e.generate("", "the question", None, S0))
    assert "system" not in client.calls[0]
    assert client.calls[0]["messages"] == [{"role": "user", "content": "the question"}]
    asyncio.run(e.generate("be brief", "the question", None, S0))
    assert client.calls[1]["system"] == "be brief"


def test_openai_reasoning_field_and_logprobs_are_captured():
    lp = SimpleNamespace(content=[SimpleNamespace(token="(", logprob=-0.1, top_logprobs=[SimpleNamespace(token="(", logprob=-0.1)]),
                                  SimpleNamespace(token="A", logprob=-0.2, top_logprobs=[SimpleNamespace(token="A", logprob=-0.2), SimpleNamespace(token="B", logprob=-1.7)])])
    r = chat_response("(A)")
    r.choices[0].message.reasoning_content = "thinking it over"
    r.choices[0].logprobs = lp
    client = FakeOpenAI([r])
    resp = asyncio.run(OpenAIChatEngine("m", client=client, api_key="k").generate("", "q", None, GenerationSettings(retries=0, top_logprobs=5)))
    assert client.calls[0]["logprobs"] is True and client.calls[0]["top_logprobs"] == 5
    assert resp.reasoning == "thinking it over"
    assert resp.logprobs[1]["top"][1] == {"token": "B", "logprob": -1.7}
