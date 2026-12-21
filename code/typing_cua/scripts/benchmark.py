"""Measure input-to-visible-frame from a real browser client without submitting searches."""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

import httpx
from playwright.async_api import async_playwright

QUERIES = ["北京天气", "上海今天气温", "成都周末天气", "深圳空气质量", "广州公交路线",
           "杭州西湖开放时间", "天津博物馆预约", "南京明天降雨概率", "重庆天气", "苏州最高温度",
           "武汉今天的日落时间", "西安地铁运营时间", "长沙周末活动", "青岛海边天气", "厦门旅游地图",
           "昆明未来三天天气", "哈尔滨今天最低温度", "合肥图书馆开放时间", "郑州天气预报", "济南明天的天气"]


def percentile(values, p):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, max(0, int((len(ordered) - 1) * p)))] if values else None


async def main(args):
    async with httpx.AsyncClient(trust_env=False) as client:
        health = (await client.get(args.url + "/health")).json()
        if not health.get("ready"):
            raise RuntimeError(health)
    cases = json.loads(Path(args.cases).read_text()) if args.cases else QUERIES
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    results = []
    async with async_playwright() as p:
        chromium = await p.chromium.launch(headless=True)
        page = await chromium.new_page(viewport={"width": 1500, "height": 900})
        await page.goto(args.url)
        await page.wait_for_function("!document.querySelector('#input').disabled")
        for query in cases:
            text = "请搜索一下" + query
            try:
                await page.locator("#input").fill(text)
                await page.wait_for_function("query => document.querySelector('#status').textContent.startsWith('已准备')"
                                             " && document.querySelector('#status').dataset.query === query"
                                             " && document.querySelector('#visible').textContent !== '—'",
                                             arg=query, timeout=15000)
                values = await page.evaluate("Object.fromEntries(['visible','model','browser'].map(k=>"
                                             "[k,parseInt(document.querySelector('#'+k).textContent)]))")
                actual = await page.locator("#status").get_attribute("data-query")
                results.append({"query": query, "prepared_query": actual, "ok": True, **values})
            except Exception as exc:
                results.append({"query": query, "ok": False, "error": str(exc)[:500]})
            await page.locator("#cancel").click()
            await asyncio.sleep(.1)
        await page.screenshot(path=str(output / "benchmark.png"))
        await chromium.close()
    visible = [r["visible"] for r in results if r["ok"]]
    report = {"health": health, "cases": results, "count": len(results), "success": len(visible),
              "visible_p50_ms": percentile(visible, .5), "visible_p95_ms": percentile(visible, .95),
              "under_1s": sum(x < 1000 for x in visible),
              "under_1s_fraction_all_cases": sum(x < 1000 for x in visible) / len(results)}
    (output / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:18080")
    parser.add_argument("--cases")
    parser.add_argument("--output", default="outputs/benchmark")
    asyncio.run(main(parser.parse_args()))
