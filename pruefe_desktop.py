"""Lokaler Integrationstest unter Windows mit installierten Abhängigkeiten."""
import json
import os
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path


class DesktopTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        os.environ["JARVIS_HOME"] = cls.temp.name
        os.environ["JARVIS_CITY"] = "Berlin"
        import lokal

        cls.app = lokal
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), lokal.Handler)
        cls.addClassCleanup(cls.server.server_close)
        lokal.HOST = f"127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.server.shutdown)

    def call(self, method, path, payload=None):
        with_connection = HTTPConnection(self.app.HOST, timeout=5)
        try:
            headers = {"Origin": "http://" + self.app.HOST, "X-Jarvis": "1"}
            body = json.dumps(payload) if payload is not None else None
            with_connection.request(method, path, body=body, headers=headers)
            response = with_connection.getresponse()
            self.assertEqual(response.status, 200)
            return response.read()
        finally:
            with_connection.close()

    def test_dashboard(self):
        self.assertIn("Systemtelemetrie".upper(), self.call("GET", "/").decode())

    def test_languages(self):
        for question, lang in [("Was kannst du alles machen?", "de"), ("Neler yapabilirsin?", "tr")]:
            result = json.loads(self.call("POST", "/ask", {"q": question, "lang": "auto"}))
            self.assertEqual(result["lang"], lang)
            self.assertTrue(result["answer"])
            self.assertEqual(result["action"], "none")

    def test_data_directory(self):
        self.assertEqual(self.app.NOTES.parent, Path(self.temp.name).resolve())
        self.assertEqual(self.app.weather_request("Wetter heute")[2], "Berlin")
        self.assertEqual(self.app.weather_request("Wetter in Samsung")[2], "Samsun")


if __name__ == "__main__":
    unittest.main()
