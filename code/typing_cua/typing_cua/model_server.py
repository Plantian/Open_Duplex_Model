"""Small text-only extraction service on the existing torch_npu environment."""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import threading
import time
from contextlib import asynccontextmanager
from queue import Empty

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse


def tokenize_messages(tokenizer, messages, device):
    prompt = tokenizer.apply_chat_template(messages, tokenize=False,
                                           add_generation_prompt=True, enable_thinking=False)
    return tokenizer(prompt, return_tensors="pt").to(device)


def create_app(args):
    engine = {}
    inference_lock = asyncio.Lock()

    @asynccontextmanager
    async def lifespan(app):
        os.environ["OMP_NUM_THREADS"] = str(args.threads)
        os.environ["MKL_NUM_THREADS"] = str(args.threads)
        import torch
        torch.set_num_threads(args.threads)
        if args.device.startswith("npu"):
            import torch_npu  # registers the NPU backend in the supplied image
        from transformers import AutoModelForImageTextToText, AutoTokenizer

        def load():
            tokenizer = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
            model = AutoModelForImageTextToText.from_pretrained(
                args.model, local_files_only=True, dtype=torch.bfloat16,
                attn_implementation="eager",
            ).to(args.device).eval()
            engine.update(model=model, tokenizer=tokenizer)
            tokens = tokenize_messages(tokenizer, [{"role": "user", "content": "只回复 OK"}], args.device)
            with torch.inference_mode():
                model.generate(**tokens, max_new_tokens=2, do_sample=False)
            if args.device.startswith("npu"):
                torch.npu.synchronize()
            print(json.dumps({"kind": "model_ready", "model": args.model,
                              "device": args.device}, ensure_ascii=False), flush=True)

        await asyncio.to_thread(load)
        yield
        engine.clear()

    app = FastAPI(lifespan=lifespan)

    @app.get("/health")
    async def health():
        return {"ready": bool(engine), "device": args.device, "model": args.model}

    @app.post("/v1/chat/completions")
    async def completion(request: Request):
        payload = await request.json()
        messages = payload.get("messages", [])
        if (not isinstance(messages, list) or not 1 <= len(messages) <= 4 or
                any(not isinstance(m, dict) or m.get("role") not in {"system", "user", "assistant"} or
                    not isinstance(m.get("content"), str) or len(m["content"]) > 2000 for m in messages)):
            return JSONResponse({"error": "invalid messages"}, status_code=400)
        if not payload.get("stream"):
            return JSONResponse({"error": "this small service requires stream=true"}, status_code=400)
        max_tokens = payload.get("max_tokens", 96)
        if not isinstance(max_tokens, int) or not 1 <= max_tokens <= 128:
            return JSONResponse({"error": "invalid max_tokens"}, status_code=400)

        async def generate():
            import torch
            from transformers import StoppingCriteria, StoppingCriteriaList, TextIteratorStreamer
            stop = threading.Event()
            failure = []

            class Cancelled(StoppingCriteria):
                def __call__(self, input_ids, scores, **kwargs):
                    return stop.is_set()

            async with inference_lock:
                tokenizer = engine["tokenizer"]
                inputs = tokenize_messages(tokenizer, messages, args.device)
                streamer = TextIteratorStreamer(tokenizer, skip_prompt=True, skip_special_tokens=True, timeout=.1)

                def run():
                    try:
                        with torch.inference_mode():
                            engine["model"].generate(
                                **inputs, max_new_tokens=max_tokens, do_sample=False, streamer=streamer,
                                stopping_criteria=StoppingCriteriaList([Cancelled()]),
                            )
                    except Exception as exc:
                        failure.append(str(exc))
                        streamer.end()

                worker = threading.Thread(target=run, daemon=True)
                worker.start()
                started = time.perf_counter()
                try:
                    while True:
                        try:
                            piece = await asyncio.to_thread(streamer.text_queue.get, True, .1)
                        except Empty:
                            if not worker.is_alive():
                                break
                            continue
                        if piece == streamer.stop_signal:
                            break
                        if piece:
                            yield "data: " + json.dumps({"choices": [{"delta": {"content": piece}}]}) + "\n\n"
                    if failure:
                        yield "data: " + json.dumps({"error": failure[0]}) + "\n\n"
                    yield "data: [DONE]\n\n"
                finally:
                    stop.set()
                    # Keep the model lock until the previous generation has actually stopped.
                    import anyio
                    with anyio.CancelScope(shield=True):
                        await asyncio.to_thread(worker.join)
                    print(json.dumps({"kind": "generation_end", "ms": (time.perf_counter() - started) * 1000,
                                      "cancelled": await request.is_disconnected()}), flush=True)

        return StreamingResponse(generate(), media_type="text/event-stream")

    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--device", default="npu:0")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8091)
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    uvicorn.run(create_app(args), host=args.host, port=args.port)


if __name__ == "__main__":
    main()
