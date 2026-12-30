import os
import tempfile
import unittest

import app as ultron


class UltronTests(unittest.TestCase):

    def setUp(self):
        self.temp_db = tempfile.NamedTemporaryFile(delete=False)
        self.temp_db.close()

        ultron.DB_PATH = self.temp_db.name
        ultron.app.config["TESTING"] = True

        self.client = ultron.app.test_client()

    def tearDown(self):
        if os.path.exists(self.temp_db.name):
            os.remove(self.temp_db.name)

    def test_homepage(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_chat_empty_message(self):
        response = self.client.post(
            "/chat",
            json={"message": ""}
        )
        self.assertEqual(response.status_code, 400)

    def test_chat_without_api_key(self):
        ultron.OPENAI_API_KEY = ""

        response = self.client.post(
            "/chat",
            json={"message": "Olá, ULTRON"}
        )

        self.assertEqual(response.status_code, 200)

    def test_task_empty_title(self):
        response = self.client.post(
            "/tasks",
            json={"title": ""}
        )
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
