"""Chainlit app. Run from this folder: chainlit run app.py"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

import chainlit as cl
from chainlit.input_widget import Select, Slider, Switch, TextInput
from langchain_core.chat_history import InMemoryChatMessageHistory

from chatbot.auth import auth_enabled, verify_user
from chatbot.chat_log import ChatLog
from scenario_designer.designer import ScenarioDesigner
from scenario_designer.request import ENV_TYPES, MAX_SCENARIOS, MIN_SCENARIOS, ROAD_TYPES, ROAD_USERS, ScenarioRequest

TUTORIAL_VIDEO = Path(os.getenv("TUTORIAL_VIDEO", "public/tutorial.mp4"))
TUTORIAL_WAIT_S = 5
TYPING_DELAY_S = 0.02
INTRO = (
    "Optionally start by selecting features like operational design domain (ODD), dynamic elements or other "
    "constraints. Then describe your high-level scenario needs - the system will guide you step by step."
)


def load_designer() -> ScenarioDesigner:
    """SCENARIO_DESIGNER_BACKEND=demo replays a recorded answer; anything else loads the local LLM."""
    if os.getenv("SCENARIO_DESIGNER_BACKEND", "hf") == "demo":
        from scenario_designer.demo import demo_chat_model

        return ScenarioDesigner(demo_chat_model())
    from scenario_designer.llm import DEFAULT_MODEL_ID, load_chat_model

    return ScenarioDesigner(load_chat_model(os.getenv("MODEL_ID", DEFAULT_MODEL_ID)))


designer = load_designer()
chat_log = ChatLog(os.getenv("CHAT_LOG_DIR", "chat_logs"))

if auth_enabled():

    @cl.password_auth_callback
    async def auth_callback(email: str, password: str):
        user = await cl.make_async(verify_user)(email, password)
        if user:
            return cl.User(identifier=email, metadata={"role": "user", "name": user["name"]})
        return None


def user_name() -> str:
    user = cl.user_session.get("user")
    return (user.metadata.get("name") if user else None) or "User"


async def type_message(text: str) -> None:
    msg = cl.Message("")
    await msg.send()
    for char in text:
        await msg.stream_token(char)
        await asyncio.sleep(TYPING_DELAY_S)
    await msg.update()


def settings_widgets() -> list:
    return [
        Select(id="ODD_env_type", label="Choose ODD environment", values=ENV_TYPES, initial_index=0),
        Select(id="ODD_road_type", label="Choose ODD road type", values=ROAD_TYPES),
        Select(id="Other_road_users", label="Type of other road users", values=ROAD_USERS),
        TextInput(
            id="scenario_goal",
            label="Scenario Intent or Goal",
            placeholder="Specify the primary objective of the scenario...",
            multiline=True,
        ),
        Slider(
            id="No_of_scenarios",
            label="How many scenarios do you want to generate?",
            initial=MIN_SCENARIOS,
            min=MIN_SCENARIOS,
            max=MAX_SCENARIOS,
            step=1,
        ),
        Switch(
            id="restrict_test_category",
            label="Restrict to Official Test Categories (e.g., ACC, ALKS, LKA, AEB)",
            initial=False,
            description="Planned feature: the category is recorded but not yet used by the prompt.",
        ),
        TextInput(
            id="desired_test_category",
            label="Test Category",
            placeholder="Please name your desired test category",
            description="Only applicable if restriction is turned ON.",
        ),
    ]


@cl.action_callback("skip_tutorial")
async def on_skip(action: cl.Action):
    cl.user_session.set("skip", True)


async def show_tutorial() -> None:
    if not TUTORIAL_VIDEO.is_file():
        return
    skip = cl.Action(name="skip_tutorial", payload={"skip": True}, label="Skip Tutorial", icon="fast-forward")
    video = cl.Video(name="tutorial", path=str(TUTORIAL_VIDEO), display="inline")
    msg = await cl.Message(content="Watch the tutorial or skip ahead:", elements=[video], actions=[skip]).send()
    for _ in range(TUTORIAL_WAIT_S):
        if cl.user_session.get("skip"):
            break
        await asyncio.sleep(1)
    await msg.remove_actions()


@cl.on_chat_start
async def start():
    cl.user_session.set("history", InMemoryChatMessageHistory())
    await type_message(f"Hi {user_name()}! Welcome to the ScenarioEngine.")
    await show_tutorial()
    await type_message(INTRO)
    settings = await cl.ChatSettings(settings_widgets()).send()
    cl.user_session.set("settings", settings)


@cl.on_settings_update
async def on_settings_update(settings: dict):
    cl.user_session.set("settings", settings)


@cl.on_message
async def handle_message(message: cl.Message):
    settings = cl.user_session.get("settings") or {}
    request = ScenarioRequest.from_settings(settings, message.content)
    try:
        response = await cl.make_async(designer.design)(request)
    except Exception as error:  # report generation errors in the chat instead of failing silently
        await cl.Message(content=f"Scenario generation failed: {error}").send()
        return

    history = cl.user_session.get("history")
    history.add_user_message(message.content)
    history.add_ai_message(response)
    chat_log.save(user_name(), dict(settings), request.to_dict(), response)
    await cl.Message(content=response).send()
