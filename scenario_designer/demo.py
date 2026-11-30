"""Demo backend: replays a recorded model response, so the UI runs without a GPU."""

from importlib import resources

from langchain_core.language_models.fake_chat_models import FakeListChatModel


def demo_response() -> str:
    return resources.files("scenario_designer").joinpath("demo_response.md").read_text(encoding="utf-8")


def demo_chat_model() -> FakeListChatModel:
    return FakeListChatModel(responses=[demo_response()])
