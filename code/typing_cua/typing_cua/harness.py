"""Action preparation, execution and observation boundaries for software adapters."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Protocol


@dataclass(frozen=True)
class ActionPlan:
    task_id: str
    revision: int
    software: str
    action: str
    value: str


class SoftwareAdapter(Protocol):
    name: str

    async def prepare(self, plan: ActionPlan, current: Callable[[], bool]) -> float | None: ...
    async def execute(self, plan: ActionPlan, current: Callable[[], bool]) -> str | None: ...
    async def observe(self) -> dict: ...
    async def reset(self, current: Callable[[], bool]) -> None: ...


class BingAdapter:
    name = "browser.bing"

    def __init__(self, browser):
        self.browser = browser

    def validate(self, plan: ActionPlan):
        if plan.software != self.name or plan.action != "search":
            raise ValueError("action does not belong to this software adapter")

    async def prepare(self, plan: ActionPlan, current):
        self.validate(plan)
        return await self.browser.prefill(plan.value, plan.revision, current)

    async def execute(self, plan: ActionPlan, current):
        self.validate(plan)
        return await self.browser.submit(plan.value, plan.revision, current)

    async def observe(self):
        if hasattr(self.browser, "result_evidence"):
            return await self.browser.result_evidence()
        return {}

    async def reset(self, current):
        await self.browser.reset(current)
