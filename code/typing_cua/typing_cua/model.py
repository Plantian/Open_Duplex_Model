from __future__ import annotations

import asyncio
import json
import re
import time
from dataclasses import dataclass

import httpx

SYSTEM_PROMPT = """你是电脑助手的搜索参数规划器，输入可能尚未写完。
只输出 {"object":"要查的核心对象","need":"最核心的动作或限定词"}。
对象放在前面；need只保留一个核心词。两个值必须是输入原文中的连续片段，不加词，不合并分散片段。
去掉疑问词和泛泛的方法、方式、对策。保留对象中的地点和时间。
例：怎么提高学习效率 => {"object":"学习效率","need":"提高"}。
没有需求词时need为null。闲聊或没有对象时两个值均为null。只输出JSON，不回答、不分析。"""

EXPLICIT_SEARCH_PROMPT = """用户已明确要求搜索，输入是搜索参数，可能尚未写完。
只输出 {"query":"输入原文"}，完整复制输入，不改写、不回答、不执行。"""


def search_body(text: str) -> str:
    match = re.search(r"(?:^|[\s，,。；;])(?:请\s*)?(?:搜索|查找|查询|查阅|搜)(?:一下|下|\s+)\s*(.*)", text)
    if not match:
        match = re.match(r"(?:请|帮我)\s*(?:搜索|查找|查询|查阅|搜)\s*(.*)", text)
    return match.group(1).strip() if match else text.strip()


@dataclass(frozen=True)
class Draft:
    query: str | None
    backend: str


def parse_draft(raw: str, text: str, backend: str) -> Draft:
    try:
        result = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("model output is not a complete JSON object") from exc
    if not isinstance(result, dict):
        raise ValueError("model output must be an object")
    if set(result) == {"object", "need"}:
        topic, need = result["object"], result["need"]
        if topic is None:
            if need is not None:
                raise ValueError("a null object must have a null need")
            return Draft(None, backend)
        values = [topic] + ([need] if need is not None else [])
        if any(not isinstance(v, str) or not v.strip() or v.strip() not in text for v in values):
            raise ValueError("object and need must come from the current input")
        query = topic.strip()
        if need is not None and need.strip() not in query:
            query += " " + need.strip()
    elif set(result) in ({"topic", "terms"}, {"entity", "terms"}):
        topic, terms = result.get("entity", result.get("topic")), result["terms"]
        if not isinstance(terms, list) or len(terms) > 8:
            raise ValueError("terms must be a bounded list")
        if topic is None:
            if terms:
                raise ValueError("a null topic must have no terms")
            return Draft(None, backend)
        if not isinstance(topic, str) or not topic.strip():
            raise ValueError("topic must be nonempty text")
        values = [topic, *terms]
        if any(not isinstance(v, str) or not v.strip() or v.strip() not in text for v in values):
            raise ValueError("topic and terms must come from the current input")
        query = " ".join(dict.fromkeys(v.strip() for v in values))
    elif set(result) == {"query"}:  # keeps the explicit offline fixture / older endpoints compatible
        query = result["query"]
    else:
        raise ValueError("model output must contain object/need, topic/terms or query")
    if query is None:
        return Draft(None, backend)
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must be nonempty text or null")
    query = query.strip()
    parts = query.split()
    if len(query) > 200 or any(part not in text for part in parts):
        raise ValueError("each search term must occur in the current input")
    if len(query) == 1 and search_body(text) != query:
        raise ValueError("a single character cannot stand for a longer search request")
    if re.fullmatch(r"(?:请\s*)?(?:搜索|查找|查询|查阅|搜)(?:一下|下)?", query) and search_body(text) != query:
        return Draft(None, backend)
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
        content_text = search_body(text)
        if not content_text:
            return Draft(None, "empty-input-rule")
        explicit = content_text != text.strip()
        prompt = EXPLICIT_SEARCH_PROMPT if explicit else SYSTEM_PROMPT
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": prompt},
                         {"role": "user", "content": content_text}],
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
                    draft = parse_draft(content, content_text, self.model)
                    if explicit and draft.query != content_text:
                        raise ValueError("explicit search parameters must be preserved")
                    return draft
                except ValueError:
                    pass
        draft = parse_draft(content, content_text, self.model)
        if explicit and draft.query != content_text:
            raise ValueError("explicit search parameters must be preserved")
        return draft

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
