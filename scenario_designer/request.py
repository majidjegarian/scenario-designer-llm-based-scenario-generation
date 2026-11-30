"""Structured input payload passed from the Chatbot to the Scenario Designer."""

from __future__ import annotations

from dataclasses import asdict, dataclass

ENV_TYPES = ["Urban", "Suburban", "Rural", "Highway", "Offroad"]
ROAD_TYPES = ["Intersection", "Curves", "Merges", "Exits", "Interchanges", "Roundabout"]
ROAD_USERS = ["Pedestrians", "Bicyclists", "Vehicles", "Animals"]
MIN_SCENARIOS, MAX_SCENARIOS = 1, 20
NOT_SPECIFIED = "Not specified"


@dataclass
class ScenarioRequest:
    env_type: str | None
    road_type: str | None
    road_users: str | None
    user_goal: str
    no_of_scenarios: int
    user_query: str
    test_category: str | None = None

    def __post_init__(self):
        self.no_of_scenarios = min(max(int(self.no_of_scenarios), MIN_SCENARIOS), MAX_SCENARIOS)
        self.user_goal = (self.user_goal or "").strip()
        self.user_query = (self.user_query or "").strip()

    @classmethod
    def from_settings(cls, settings: dict, user_query: str) -> ScenarioRequest:
        """Build the payload from the Chainlit settings panel and the chat message."""
        category = None
        if settings.get("restrict_test_category") and settings.get("desired_test_category"):
            category = settings["desired_test_category"].strip() or None
        return cls(
            env_type=settings.get("ODD_env_type"),
            road_type=settings.get("ODD_road_type"),
            road_users=settings.get("Other_road_users"),
            user_goal=settings.get("scenario_goal") or "",
            no_of_scenarios=settings.get("No_of_scenarios") or MIN_SCENARIOS,
            user_query=user_query,
            test_category=category,
        )

    @classmethod
    def from_dict(cls, data: dict) -> ScenarioRequest:
        fields = cls.__dataclass_fields__
        return cls(**{key: value for key, value in data.items() if key in fields})

    def to_dict(self) -> dict:
        data = asdict(self)
        if data["test_category"] is None:
            del data["test_category"]
        return data

    def prompt_inputs(self) -> dict:
        """Values for the prompt template; empty selections become 'Not specified'."""
        return {
            "env_type": self.env_type or NOT_SPECIFIED,
            "road_type": self.road_type or NOT_SPECIFIED,
            "road_users": self.road_users or NOT_SPECIFIED,
            "user_goal": self.user_goal or NOT_SPECIFIED,
            "no_of_scenarios": self.no_of_scenarios,
            "user_query": self.user_query,
        }
