"""Scenario Designer: prompt | chat model | string output."""

from __future__ import annotations

from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser

from scenario_designer.prompt import build_prompt
from scenario_designer.request import ScenarioRequest


class ScenarioDesigner:
    def __init__(self, chat_model: BaseChatModel):
        self.chain = build_prompt() | chat_model | StrOutputParser()

    def design(self, request: ScenarioRequest) -> str:
        """Return the abstract scenarios (Part I narrative + Part II JSON) as Markdown."""
        return self.chain.invoke(request.prompt_inputs())
