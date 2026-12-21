from __future__ import annotations

import argparse
import asyncio
import html
import json
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from importlib.resources import files
from urllib.parse import urlencode, urlparse

import httpx
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

from .browser import Browser
from .model import FixtureModel, ModelClient
from .session import Session


def create_app(args) -> FastAPI:
    local_host = "[::1]" if args.host == "::" else "127.0.0.1"
    browser = Browser(
        "https://cn.bing.com/?setlang=zh-hans" if args.search_engine == "bing"
        else f"http://{local_host}:{args.port}/sandbox", args.driver, args.headless,
        field_selector="#sb_form_q" if args.search_engine == "bing" else "#query",
    )
    model = FixtureModel() if args.fixture_model else ModelClient(
        args.model_url, args.model_name, os.environ.get("TYPING_CUA_API_KEY", ""))
    events = []
    runtime = {"ready": False, "error": None, "session": None, "submissions": [], "owner": None,
               "phase": "browser"}
    log_path = Path(args.output_dir) / "events.jsonl"
    log_path.parent.mkdir(parents=True, exist_ok=True)

    def record(event):
        row = {"time_ns": time.monotonic_ns(), **event}
        events.append(row)
        del events[:-200]
        with log_path.open("a", encoding="utf-8") as out:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")

    async def initialize():
        try:
            # The sandbox page is hosted by this app: wait until uvicorn starts accepting HTTP.
            async with httpx.AsyncClient(trust_env=False) as client:
                for _ in range(100):
                    try:
                        await client.get(f"http://{local_host}:{args.port}/health", timeout=.2)
                        break
                    except httpx.HTTPError:
                        await asyncio.sleep(.1)
                else:
                    raise RuntimeError("gateway did not begin accepting requests")
            await browser.start()
            if not args.fixture_model:
                runtime["phase"] = "model"
                await model.wait_ready()
            runtime["ready"] = True
            runtime["phase"] = "ready"
            record({"kind": "browser_ready", "driver": args.driver})
        except Exception as exc:
            runtime["error"] = str(exc)[-2000:]
            record({"kind": "startup_error", "reason": runtime["error"]})

    @asynccontextmanager
    async def lifespan(app):
        initializer = asyncio.create_task(initialize())
        try:
            yield
        finally:
            initializer.cancel()
            await asyncio.gather(initializer, return_exceptions=True)
            if runtime["session"]:
                await runtime["session"].close()
            await browser.close()
            await model.close()

    app = FastAPI(lifespan=lifespan)
    app.state.runtime, app.state.browser = runtime, browser

    @app.get("/")
    async def index():
        return HTMLResponse(files("typing_cua").joinpath("web/index.html").read_text())

    @app.get("/health")
    async def health():
        return {"ready": runtime["ready"], "error": runtime["error"], "driver": args.driver,
                "model": "offline-fixture" if args.fixture_model else args.model_name,
                "search_engine": args.search_engine, "phase": runtime["phase"]}

    @app.get("/events")
    async def event_list():
        return {"events": events, "submissions": runtime["submissions"]}

    @app.get("/frame")
    async def frame(source: str = "browser", image_format: str = "jpeg"):
        if not runtime["ready"]:
            return JSONResponse({"error": runtime["error"] or "starting"}, status_code=503)
        if source not in {"browser", "desktop"} or image_format not in {"jpeg", "png"}:
            return JSONResponse({"error": "invalid preview format"}, status_code=400)
        data, revision, media_type = await browser.capture(source, image_format)
        return Response(data, media_type=media_type, headers={
            "Cache-Control": "no-store", "X-Draft-Revision": str(revision)})

    @app.get("/sandbox")
    async def sandbox():
        return HTMLResponse("""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<style>body{font:20px sans-serif;background:#f3f6fa;margin:0;padding:100px 80px}
h1{color:#173757}input{font:24px sans-serif;width:650px;padding:16px;border:2px solid #2563eb;border-radius:9px}
button{font:22px sans-serif;padding:17px;background:#2563eb;color:white;border:0;border-radius:8px}
p{color:#607080}</style><h1>远端浏览器 · 搜索</h1>
<form action="/go" method="get"><input id="query" name="q" autocomplete="off" autofocus>
<button id="search" type="submit">搜索</button></form>
<p>输入时准备搜索内容；按 Enter 后执行。</p></html>""")

    @app.get("/go")
    async def search(q: str):
        # This independent HTTP receipt proves the browser actually submitted its form.
        if not q or len(q) > 200:
            return JSONResponse({"error": "invalid query"}, status_code=400)
        runtime["submissions"].append(q)
        record({"kind": "browser_form_submitted", "query": q})
        if args.search_engine == "baidu":
            return RedirectResponse("https://www.baidu.com/s?" + urlencode({"wd": q}), status_code=303)
        return HTMLResponse(f"<html lang='zh-CN'><meta charset='utf-8'><h1>搜索已提交</h1>"
                            f"<p id='submitted-query'>{html.escape(q)}</p><p>离线验收页</p></html>")

    @app.websocket("/ws")
    async def conversation(ws: WebSocket):
        origin = ws.headers.get("origin")
        allowed_hosts = {ws.headers.get("host"), ws.headers.get("x-forwarded-host")}
        if origin and urlparse(origin).netloc not in allowed_hosts:
            await ws.close(code=1008)
            return
        await ws.accept()
        if not runtime["ready"] or runtime["owner"] is not None:
            await ws.send_json({"kind": "unavailable", "reason": runtime["error"] or "桌面未就绪或已有会话"})
            await ws.close(code=1013)
            return
        runtime["owner"] = ws
        send_lock = asyncio.Lock()

        async def emit(event):
            if event.get("kind") == "submitted" and args.search_engine == "bing":
                runtime["submissions"].append(event["query"])
            record(event)
            async with send_lock:
                await ws.send_json(event)

        session = Session(model, browser, emit, args.debounce_ms)
        runtime["session"] = session
        await emit({"kind": "connected", "model": "offline-fixture" if args.fixture_model else args.model_name,
                    "driver": args.driver})
        try:
            while True:
                event = await ws.receive_json()
                if not isinstance(event, dict):
                    raise ValueError("expected a JSON object")
                if event.get("kind") == "frame_visible":
                    record(event)
                    continue
                try:
                    await session.receive(event)
                except ValueError as exc:
                    await emit({"kind": "error", "reason": str(exc)})
        except WebSocketDisconnect:
            pass
        finally:
            await session.close()
            runtime["session"], runtime["owner"] = None, None
            # An abandoned session cannot leave a prepared action for a new client.
            await browser.reset(lambda: True)

    return app


def main():
    parser = argparse.ArgumentParser(description="Typed streaming browser interaction")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--model-url", default="http://127.0.0.1:8091/v1")
    parser.add_argument("--model-name", default="Qwen3.5-4B")
    parser.add_argument("--driver", choices=["cua", "playwright"], default="cua")
    parser.add_argument("--search-engine", choices=["bing", "baidu", "fixture"], default="bing")
    parser.add_argument("--fixture-model", action="store_true")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--debounce-ms", type=int, default=100)
    parser.add_argument("--output-dir", default="outputs/typing_cua")
    args = parser.parse_args()
    if not 0 <= args.debounce_ms <= 1000:
        parser.error("debounce-ms must be between 0 and 1000")
    uvicorn.run(create_app(args), host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
