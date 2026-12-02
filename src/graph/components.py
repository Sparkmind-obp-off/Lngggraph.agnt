"""LangChain components used *inside* LangGraph nodes.

Only components whose async path is native are used. Several langchain-core
defaults (e.g. ``BaseChatModel._agenerate``, ``BaseOutputParser.aparse``)
fall back to ``loop.run_in_executor`` which needs OS threads; Pyodide/Workers
have none. The fake model below therefore implements ``_agenerate`` directly
and the plan is parsed in plain Python instead of an output parser.
"""

from __future__ import annotations

from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.prompts import ChatPromptTemplate

PLAN_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", "You are a production planner for {capability} assets. Reply with numbered steps."),
        ("human", "{brief}"),
    ]
)


class DeterministicPlannerModel(BaseChatModel):
    """Offline, zero-cost chat model with a deterministic plan output."""

    @property
    def _llm_type(self) -> str:
        return "orvethen-deterministic-planner"

    def _plan_text(self, messages: list[BaseMessage]) -> str:
        system = str(messages[0].content) if messages else ""
        brief = str(messages[-1].content) if messages else ""
        capability = system.split(" for ", 1)[-1].split(" assets", 1)[0] if " for " in system else "asset"
        summary = " ".join(brief.split())[:80]
        return "\n".join(
            [
                f"1. Interpret brief: {summary}",
                f"2. Select a {capability} provider that passes policy",
                f"3. Generate {capability} draft via provider adapter",
                "4. Evaluate output against brief and limits",
            ]
        )

    def _generate(self, messages: list[BaseMessage], stop: list[str] | None = None, run_manager: Any = None, **kwargs: Any) -> ChatResult:
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=self._plan_text(messages)))])

    async def _agenerate(self, messages: list[BaseMessage], stop: list[str] | None = None, run_manager: Any = None, **kwargs: Any) -> ChatResult:
        return self._generate(messages, stop=stop, **kwargs)


def parse_numbered_steps(text: str, max_steps: int = 10) -> list[str]:
    steps = [line.strip() for line in text.splitlines() if line.strip()[:1].isdigit()]
    return steps[:max_steps]
