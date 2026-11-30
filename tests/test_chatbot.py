import importlib
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from chatbot.auth import check_password, hash_password, verify_user
from chatbot.chat_log import ChatLog
from scenario_designer.request import ScenarioRequest
from tests.fakes import FakeConnection


class AuthTest(unittest.TestCase):
    def test_hash_and_check(self):
        stored = hash_password("secret", iterations=1000)
        self.assertTrue(stored.startswith("pbkdf2_sha256$1000$"))
        self.assertNotIn("secret", stored)
        self.assertTrue(check_password("secret", stored))
        self.assertFalse(check_password("wrong", stored))
        self.assertNotEqual(stored, hash_password("secret", iterations=1000))  # salted

    def test_malformed_hash_is_rejected(self):
        self.assertFalse(check_password("secret", "secret"))
        self.assertFalse(check_password("secret", "md5$1$00$00"))

    def test_verify_user(self):
        row = (1, "user@example.com", "Test User", hash_password("pw", iterations=1000))
        conn = FakeConnection(row)
        user = verify_user("user@example.com", "pw", connect=lambda: conn)
        self.assertEqual(user, {"id": 1, "email": "user@example.com", "name": "Test User"})
        self.assertTrue(conn.closed)
        sql, params = conn.executed[0]
        self.assertNotIn("password", params)  # the password is never sent to the database
        self.assertIsNone(verify_user("user@example.com", "bad", connect=lambda: FakeConnection(row)))
        self.assertIsNone(verify_user("nobody@example.com", "pw", connect=lambda: FakeConnection(None)))


class ChatLogTest(unittest.TestCase):
    def test_interactions_are_appended(self):
        request = ScenarioRequest("Urban", "Intersection", "Pedestrians", "AEB", 2, "crossing")
        with tempfile.TemporaryDirectory() as tmp:
            log = ChatLog(Path(tmp) / "logs")
            path = log.save("Test User/1", {"ODD_env_type": "Urban"}, request.to_dict(), "answer 1")
            log.save("Test User/1", {"ODD_env_type": "Urban"}, request.to_dict(), "answer 2")
            self.assertEqual(path.name, "Test_User_1_chat_log.json")
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["total_interactions"], 2)
            self.assertEqual(data["interactions"][1]["ai_response"], "answer 2")
            self.assertEqual(data["interactions"][0]["payload"]["no_of_scenarios"], 2)
            self.assertEqual(list(path.parent.glob("*.tmp")), [])


@unittest.skipUnless(importlib.util.find_spec("chainlit"), "chainlit not installed")
class AppTest(unittest.TestCase):
    def test_settings_panel_matches_request_fields(self):
        env = {"SCENARIO_DESIGNER_BACKEND": "demo", "DB_NAME": ""}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, env):
            cwd = os.getcwd()
            os.chdir(tmp)  # Chainlit writes its config into the working directory
            try:
                app = importlib.import_module("chatbot.app")
            finally:
                os.chdir(cwd)
        ids = {widget.id for widget in app.settings_widgets()}
        settings = {widget_id: None for widget_id in ids}
        settings["No_of_scenarios"] = 4
        request = ScenarioRequest.from_settings(settings, "q")
        self.assertEqual(request.no_of_scenarios, 4)
        expected = {
            "ODD_env_type",
            "ODD_road_type",
            "Other_road_users",
            "scenario_goal",
            "No_of_scenarios",
            "restrict_test_category",
            "desired_test_category",
        }
        self.assertEqual(ids, expected)
        self.assertIn("Abstract Scenario [1]", app.designer.design(request))
