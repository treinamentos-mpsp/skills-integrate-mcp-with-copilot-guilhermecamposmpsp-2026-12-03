import hashlib
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.app import PASSWORD_ITERATIONS, activities, app, teacher_sessions


class TeacherAuthTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        salt = bytes.fromhex("a1" * 16)
        password_hash = hashlib.pbkdf2_hmac(
            "sha256", b"test-password", salt, PASSWORD_ITERATIONS
        ).hex()
        teachers_file = Path(self.directory.name) / "teachers.json"
        teachers_file.write_text(json.dumps({
            "teacher": {"salt": salt.hex(), "password_hash": password_hash}
        }))
        environment = patch.dict(os.environ, {"TEACHERS_FILE": str(teachers_file)})
        environment.start()
        self.addCleanup(environment.stop)
        teacher_sessions.clear()
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_public_read_and_anonymous_writes(self):
        self.assertEqual(self.client.get("/activities").status_code, 200)
        self.assertEqual(self.client.post(
            "/activities/Chess%20Club/signup", params={"email": "test@example.com"}
        ).status_code, 401)
        self.assertEqual(self.client.delete(
            "/activities/Chess%20Club/unregister", params={"email": "michael@mergington.edu"}
        ).status_code, 401)

    def test_login_write_and_logout(self):
        self.assertEqual(self.client.post("/auth/login", json={
            "username": "teacher", "password": "wrong"
        }).status_code, 401)
        response = self.client.post("/auth/login", json={
            "username": "teacher", "password": "test-password"
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("HttpOnly", response.headers["set-cookie"])
        self.assertTrue(self.client.get("/auth/session").json()["authenticated"])
        email = "test-auth@example.com"
        self.addCleanup(lambda: activities["Chess Club"]["participants"].remove(email)
                        if email in activities["Chess Club"]["participants"] else None)
        self.assertEqual(self.client.post(
            "/activities/Chess%20Club/signup", params={"email": email}
        ).status_code, 200)
        self.assertEqual(self.client.delete(
            "/activities/Chess%20Club/unregister", params={"email": email}
        ).status_code, 200)
        self.assertEqual(self.client.post("/auth/logout").status_code, 200)
        self.assertFalse(self.client.get("/auth/session").json()["authenticated"])
        self.assertEqual(self.client.post(
            "/activities/Chess%20Club/signup", params={"email": email}
        ).status_code, 401)

    def test_expired_or_forged_session_cannot_write(self):
        teacher_sessions["expired-token"] = 0
        for token in ("expired-token", "forged-token"):
            self.client.cookies.set("teacher_session", token)
            self.assertFalse(self.client.get("/auth/session").json()["authenticated"])
            self.assertEqual(self.client.delete(
                "/activities/Chess%20Club/unregister", params={"email": "michael@mergington.edu"}
            ).status_code, 401)

    def test_missing_credentials_file_fails_closed(self):
        Path(os.environ["TEACHERS_FILE"]).unlink()
        self.assertEqual(self.client.post("/auth/login", json={
            "username": "teacher", "password": "test-password"
        }).status_code, 401)

    def test_create_teacher_account_can_log_in(self):
        script = Path(__file__).resolve().parents[1] / "src" / "create_teacher.py"
        with patch.object(sys, "argv", [str(script), "new-teacher"]), \
             patch.object(sys, "path", [str(script.parent), *sys.path]), \
             patch("getpass.getpass", side_effect=["another-test-password"] * 2):
            runpy.run_path(str(script), run_name="__main__")
        self.assertEqual(self.client.post("/auth/login", json={
            "username": "new-teacher", "password": "another-test-password"
        }).status_code, 200)


if __name__ == "__main__":
    unittest.main()