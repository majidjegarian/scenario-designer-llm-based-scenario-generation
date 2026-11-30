import json
import re
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from scenario_designer.cli import main
from scenario_designer.demo import demo_response
from scenario_designer.designer import ScenarioDesigner
from scenario_designer.prompt import build_prompt
from scenario_designer.request import NOT_SPECIFIED, ScenarioRequest
from tests.fakes import ScriptedChatModel

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "urban_intersection_request.json"


def example_request() -> ScenarioRequest:
    return ScenarioRequest.from_dict(json.loads(EXAMPLE.read_text(encoding="utf-8")))


class RequestTest(unittest.TestCase):
    def test_from_settings(self):
        settings = {
            "ODD_env_type": "Suburban",
            "ODD_road_type": None,
            "Other_road_users": "Pedestrians",
            "scenario_goal": None,
            "No_of_scenarios": 3,
            "restrict_test_category": False,
            "desired_test_category": "AEB",
        }
        request = ScenarioRequest.from_settings(settings, "  Design three critical scenarios  ")
        self.assertEqual(request.user_query, "Design three critical scenarios")
        self.assertIsNone(request.test_category)
        self.assertNotIn("test_category", request.to_dict())
        inputs = request.prompt_inputs()
        self.assertEqual(inputs["road_type"], NOT_SPECIFIED)
        self.assertEqual(inputs["user_goal"], NOT_SPECIFIED)
        self.assertEqual(inputs["no_of_scenarios"], 3)

    def test_test_category_only_when_switched_on(self):
        settings = {"restrict_test_category": True, "desired_test_category": " AEB "}
        self.assertEqual(ScenarioRequest.from_settings(settings, "q").test_category, "AEB")

    def test_number_of_scenarios_is_clamped(self):
        self.assertEqual(ScenarioRequest(None, None, None, "", 50, "q").no_of_scenarios, 20)
        self.assertEqual(ScenarioRequest(None, None, None, "", 0, "q").no_of_scenarios, 1)
        self.assertEqual(ScenarioRequest.from_settings({}, "q").no_of_scenarios, 1)


class PromptTest(unittest.TestCase):
    def test_all_inputs_are_injected(self):
        messages = build_prompt().format_messages(**example_request().prompt_inputs())
        self.assertEqual([m.type for m in messages], ["system", "human"])
        system, human = messages[0].content, messages[1].content
        self.assertIn("Environment: Urban", system)
        self.assertIn("Road Type: Intersection", system)
        self.assertIn('User query: "Scenarios with pedestrians crossing during turning maneuvers"', system)
        self.assertIn("Abstract Scenario [3]", human)
        self.assertIn('"Environment": " "', human)  # JSON braces survive templating
        for text in (system, human):
            self.assertNotRegex(text, r"\{[a-z_]+\}")
            self.assertNotIn("<|", text)  # special tokens come from the chat template

    def test_template_variables(self):
        expected = {"env_type", "road_type", "road_users", "user_goal", "no_of_scenarios", "user_query"}
        self.assertEqual(set(build_prompt().input_variables), expected)


class DesignerTest(unittest.TestCase):
    def test_design_returns_model_output(self):
        model = ScriptedChatModel(responses=["**Abstract Scenario [1]**\n..."])
        output = ScenarioDesigner(model).design(example_request())
        self.assertEqual(output, "**Abstract Scenario [1]**\n...")
        self.assertEqual(len(model.calls), 1)
        self.assertIn("Road Users: Pedestrians", model.calls[0][0].content)

    def test_demo_response_has_part_one_and_two(self):
        text = demo_response()
        self.assertEqual(len(re.findall(r"Abstract Scenario \[\d\]", text)), 3)
        blocks = re.findall(r"```json\n(.*?)```", text, re.DOTALL)
        self.assertEqual(len(blocks), 3)
        for block in blocks:
            self.assertIn("Environment", json.loads(block))


class CliTest(unittest.TestCase):
    def test_demo_run_from_request_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.md"
            self.assertEqual(main(["--demo", "--request", str(EXAMPLE), "--out", str(out)]), 0)
            self.assertEqual(out.read_text(encoding="utf-8"), demo_response())

    def test_demo_run_from_arguments(self):
        buffer = StringIO()
        with redirect_stdout(buffer):
            main(["--demo", "--env", "Highway", "--road-users", "Vehicles", "-n", "2", "cut-in at a merge"])
        self.assertIn("Abstract Scenario [1]", buffer.getvalue())

    def test_query_is_required(self):
        with self.assertRaises(SystemExit):
            main(["--demo"])
