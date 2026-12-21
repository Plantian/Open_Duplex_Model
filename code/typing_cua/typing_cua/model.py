from __future__ import annotations

import asyncio
import json
import re
import time
from dataclasses import dataclass

import httpx

SYSTEM_PROMPT = """你是实时打字助手的搜索意图提取器。用户的输入可能尚未写完。
如果当前文字已经明确要求搜索，提取当前已有的搜索内容；否则返回 null。
query 必须是输入中的连续原文，不能补全、改写或猜测后续文字。没有搜索内容时返回 null。
只输出一个 JSON 对象：{\"query\":\"搜索内容\"} 或 {\"query\":null}。
不回答问题，不输出分析，不执行搜索，不输出其他字段。"""


@dataclass(frozen=True)
class Draft:
    query: str | None
    backend: str


def parse_draft(raw: str, text: str, backend: str) -> Draft:
    try:
        result = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("model output is not a complete JSON object") from exc
    if not isinstance(result, dict) or set(result) != {"query"}:
        raise ValueError("model output must contain only query")
    query = result["query"]
    if query is None:
        return Draft(None, backend)
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must be nonempty text or null")
    query = query.strip()
    if len(query) > 200 or query not in text:
        raise ValueError("query must be a bounded substring of the current input")
    return Draft(query, backend)


class ModelClient:
    """A cancelled request closes its HTTP stream; stale outputs never reach the browser."""

    def __init__(self, base_url: str, model: str, api_key: str = ""):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(15, connect=5), trust_env=False,
            headers={"Authorization": f"Bearer {api_key}"} if api_key else {},
        )

    async def extract(self, text: str) -> Draft:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                         {"role": "user", "content": text}],
            "temperature": 0,
            "max_tokens": 96,
            "stream": True,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        content = ""
        async with self.client.stream("POST", f"{self.base_url}/chat/completions", json=payload) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line.startswith("data:"):
                    continue
                chunk = line[5:].strip()
                if chunk == "[DONE]":
                    break
                event = json.loads(chunk)
                if "error" in event:
                    raise RuntimeError(str(event["error"]))
                choices = event.get("choices", [])
                if not choices:
                    continue
                content += choices[0].get("delta", {}).get("content") or ""
                try:
                    return parse_draft(content, text, self.model)
                except ValueError:
                    pass
        return parse_draft(content, text, self.model)

    async def wait_ready(self, seconds: int = 600):
        deadline = time.monotonic() + seconds
        root = self.base_url.removesuffix("/v1")
        while time.monotonic() < deadline:
            try:
                response = await self.client.get(root + "/health", timeout=2)
                if response.is_success:
                    try:
                        if response.json().get("ready", True):
                            return
                    except ValueError:
                        return
            except httpx.HTTPError:
                pass
            await asyncio.sleep(1)
        raise TimeoutError("model service did not become ready")

    async def close(self):
        await self.client.aclose()


class FixtureModel:
    """Explicitly offline: exercises the interaction protocol without claiming model inference."""

    async def extract(self, text: str) -> Draft:
        match = re.search(r"(?:搜索|查找|搜)(?:一下)?\s*(.+)", text)
        return Draft(match.group(1).strip() if match else None, "offline-fixture")

    async def close(self):
        pass
