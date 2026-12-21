"""Exercise the actual chat page, native browser input and independent form receipt."""
from __future__ import annotations

import argparse
import asyncio
import json
import statistics
from pathlib import Path

import httpx
from playwright.async_api import async_playwright


async def main(args):
    async with httpx.AsyncClient(trust_env=False) as client:
        for _ in range(100):
            health = (await client.get(args.url + "/health")).json()
            if health.get("error"):
                raise RuntimeError(health["error"])
            if health["ready"]:
                break
            await asyncio.sleep(.1)
        else:
            raise TimeoutError("desktop did not become ready")
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        chromium = await p.chromium.launch(headless=True)
        page = await chromium.new_page(viewport={"width": 1500, "height": 900})
        await page.goto(args.url)
        await page.wait_for_function("!document.querySelector('#input').disabled")
        field = page.locator("#input")
        before = (await client_get(args.url + "/events"))["submissions"]
        for text, terms in [("请搜索一下北京", ["北京"]), ("请搜索一下北京的天气", ["北京", "天气"])]:
            await field.fill(text)
            await page.wait_for_function(
                "terms => document.querySelector('#status').textContent.startsWith('已准备') && "
                "terms.every(t => document.querySelector('#status').dataset.query.includes(t))",
                arg=terms, timeout=15000,
            )
        assert (await client_get(args.url + "/events"))["submissions"] == before
        await page.screenshot(path=str(output / "prefill.png"))
        prepared = await page.locator("#status").get_attribute("data-query")
        await field.press("Enter")
        await page.wait_for_function("document.querySelector('#status').textContent.startsWith('已提交搜索')", timeout=15000)
        receipts = (await client_get(args.url + "/events"))["submissions"]
        assert receipts == before + [prepared], receipts
        await page.screenshot(path=str(output / "submitted.png"))
        await field.press("Enter")
        await asyncio.sleep(.2)
        assert (await client_get(args.url + "/events"))["submissions"] == receipts
        # A new search can prepare, then cancellation must revoke it.
        await field.fill("请搜索一下上海天气")
        await page.wait_for_function("document.querySelector('#status').textContent.startsWith('已准备') && "
                                    "document.querySelector('#status').dataset.query.includes('上海')", timeout=15000)
        await page.locator("#cancel").click()
        await field.press("Enter")
        await asyncio.sleep(.2)
        assert (await client_get(args.url + "/events"))["submissions"] == receipts
        await page.screenshot(path=str(output / "chat.png"))
        data = await client_get(args.url + "/events")
        timings = [r["server_ms"] for r in data["events"] if r["kind"] == "prefilled"]
        visible = [r["client_ms"] for r in data["events"] if r["kind"] == "frame_visible"]
        result = {"health": health, "checks": ["incremental_native_prefill", "no_submit_while_typing",
                  "single_enter_executes", "duplicate_enter_does_not_resubmit", "cancel_revokes_action"],
                  "server_prefill_ms": timings, "client_visible_ms": visible,
                  "median_server_ms": statistics.median(timings), "submissions": receipts}
        (output / "summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        await chromium.close()


async def client_get(url):
    async with httpx.AsyncClient(trust_env=False) as client:
        return (await client.get(url)).json()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:18080")
    parser.add_argument("--output", default="outputs/smoke")
    asyncio.run(main(parser.parse_args()))
