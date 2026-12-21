from __future__ import annotations

import asyncio
import os
import time
from urllib.parse import parse_qs, urlparse

from playwright.async_api import async_playwright


class Browser:
    """Playwright owns the isolated window and reads postconditions; CUA can deliver native input."""

    def __init__(self, url: str, driver: str = "cua", headless: bool = False,
                 field_selector: str = "#query"):
        self.url = url
        self.driver_kind = driver
        self.headless = headless
        self.field_selector = field_selector
        self.lock = asyncio.Lock()
        self.revision = 0
        self.submitted = False

    async def start(self):
        if self.driver_kind == "cua" and (self.headless or not os.environ.get("DISPLAY")):
            raise RuntimeError("CUA native input requires a headed browser and DISPLAY")
        self.playwright = await async_playwright().start()
        proxy_url = os.environ.get("TYPING_CUA_BROWSER_PROXY")
        self.chromium = await self.playwright.chromium.launch(
            headless=self.headless,
            args=["--disable-dev-shm-usage", "--window-position=0,0", "--window-size=1100,760"],
            proxy={"server": proxy_url, "bypass": "localhost,127.0.0.1"} if proxy_url else None,
        )
        self.page = await self.chromium.new_page(viewport={"width": 1060, "height": 650})
        await self.page.goto(self.url, wait_until="domcontentloaded")
        await self.page.locator(self.field_selector).wait_for(state="visible")
        if self.driver_kind == "cua":
            from cua_driver import CuaDriver
            self.native = CuaDriver.create()
        await self.page.locator(self.field_selector).focus()

    async def _key(self, key: str, modifiers: list[str] | None = None):
        from cua_driver import ActionTarget, PressKeyInput
        result = await self.native.press_key(PressKeyInput(
            key=key, modifiers=modifiers, target=ActionTarget.DESKTOP(display_id="primary"),
            scope=None, session=None,
        ))
        if getattr(result, "is_error", False):
            raise RuntimeError(result.text)

    async def _type(self, text: str):
        from cua_driver import ActionTarget, TypeTextInput
        result = await self.native.type_text(TypeTextInput(
            text=text, target=ActionTarget.DESKTOP(display_id="primary"), scope=None, session=None,
        ))
        if getattr(result, "is_error", False):
            raise RuntimeError(result.text)

    async def _settled(self, operation):
        # A cancelled coordinator must not release the input lock while native delivery continues.
        task = asyncio.create_task(operation)
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            await task
            raise

    async def prefill(self, query: str, revision: int, current) -> float | None:
        async with self.lock:
            if not current():
                return None
            started = time.perf_counter()
            if self.submitted:
                if not await self.page.locator(self.field_selector).count():
                    await self.page.goto(self.url, wait_until="domcontentloaded")
                    await self.page.locator(self.field_selector).wait_for(state="visible")
                self.submitted = False
            field = self.page.locator(self.field_selector)
            if self.driver_kind == "cua":
                previous = await field.input_value()
                if previous != query:
                    await self.page.bring_to_front()
                    await field.focus()
                    selection = await field.evaluate("e => [e.selectionStart,e.selectionEnd]")
                    append = bool(previous) and query.startswith(previous) and selection == [len(previous)] * 2
                    if not append:
                        await self._settled(self._key("A", ["CTRL"]))
                    if not current():
                        return None
                    await self._settled(self._type(query[len(previous):] if append else query))
            else:
                await field.fill(query)
            await self.page.wait_for_function(
                "([selector,q]) => document.querySelector(selector).value === q",
                arg=[self.field_selector, query], timeout=2500,
            )
            # A new input can arrive during native typing. Only a current result is acknowledged.
            self.revision = revision if current() else 0
            return (time.perf_counter() - started) * 1000

    async def submit(self, query: str, revision: int, current) -> str | None:
        async with self.lock:
            if not current() or self.revision != revision:
                return None
            if await self.page.locator(self.field_selector).input_value() != query:
                raise RuntimeError("browser value changed before confirmation")
            if self.driver_kind == "cua":
                await self.page.locator(self.field_selector).focus()
                if not current():
                    return None
                await self._settled(self._key("ENTER"))
            else:
                await self.page.locator(self.field_selector).press("Enter")
            await self.page.wait_for_url(
                lambda url: parse_qs(urlparse(str(url)).query).get("q") == [query],
                wait_until="domcontentloaded", timeout=15000,
            )
            self.submitted = True
            return self.page.url

    async def reset(self, current):
        async with self.lock:
            if current():
                field = self.page.locator(self.field_selector)
                if not await field.count():
                    await self.page.goto(self.url, wait_until="domcontentloaded")
                    await field.wait_for(state="visible")
                if not current():
                    return
                if self.driver_kind == "cua":
                    await self.page.bring_to_front()
                    await field.focus()
                    await self._settled(self._key("A", ["CTRL"]))
                    if not current():
                        return
                    await self._settled(self._key("BACKSPACE"))
                else:
                    await field.fill("")
                self.revision = 0
                self.submitted = False

    async def capture(self) -> tuple[bytes, int]:
        async with self.lock:
            return await self.page.screenshot(type="jpeg", quality=70), self.revision

    async def close(self):
        if hasattr(self, "native"):
            await self.native.shutdown()
        if hasattr(self, "chromium"):
            await self.chromium.close()
        if hasattr(self, "playwright"):
            await self.playwright.stop()
