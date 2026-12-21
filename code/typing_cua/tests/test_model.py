import json

import httpx
import pytest

from typing_cua.model import ModelClient


@pytest.mark.asyncio
async def test_streaming_model_extracts_only_current_input_and_disables_thinking():
    async def handle(request):
        body = json.loads(request.content)
        assert body["stream"] and body["chat_template_kwargs"] == {"enable_thinking": False}
        assert body["messages"][-1]["content"] == "北京的天气"
        chunks = ['{"query":"北京', '的天气"}']
        payload = ''.join('data: ' + json.dumps({"choices": [{"delta": {"content": x}}]}) + '\n\n'
                          for x in chunks) + 'data: [DONE]\n\n'
        return httpx.Response(200, text=payload, headers={"content-type": "text/event-stream"})

    client = ModelClient("http://model/v1", "Qwen3.5-4B")
    await client.client.aclose()
    client.client = httpx.AsyncClient(transport=httpx.MockTransport(handle))
    result = await client.extract("请搜索一下北京的天气")
    assert result.query == "北京的天气" and result.backend == "Qwen3.5-4B"
    await client.close()
