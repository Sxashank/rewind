import json
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from unittest import mock

from rewind import case, server


class Server(unittest.TestCase):
    def setUp(self):
        shelf = tempfile.TemporaryDirectory()
        self.addCleanup(shelf.cleanup)
        for patch in (mock.patch.object(case, "SHELF", shelf.name), mock.patch.object(server, "BENCH", server.Bench()), mock.patch.object(server, "ready", list)):
            patch.start()
            self.addCleanup(patch.stop)
        self.web = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=self.web.serve_forever, daemon=True).start()
        self.addCleanup(self.web.server_close)
        self.addCleanup(self.web.shutdown)

    def ask(self, path, body=None, **headers):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(f"http://127.0.0.1:{self.web.server_port}{path}", data, {"Content-Type": "application/json", **headers})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_a_run_goes_from_request_to_shelf(self):
        self.assertEqual(self.ask("/api/run", {"world": "desk", "job": 0, "agent": "stand-in"})[0], 200)
        for _ in range(200):
            now = self.ask("/api/now")[1]
            if now["stage"] in ("done", "failed"):
                break
            time.sleep(0.05)
        self.assertEqual(now["stage"], "done", now)
        saved = self.ask("/cases/index.json")[1]
        self.assertEqual([c["id"] for c in saved], [now["case"]["id"]])
        self.assertEqual(self.ask(f"/cases/{saved[0]['id']}.json")[1], now["case"])
        self.assertTrue(now["case"]["proof"]["exact"])

    def test_bad_requests_get_a_plain_answer(self):
        for path, body in (("/api/run", {}), ("/api/run", {"world": "desk", "job": 99, "agent": "stand-in"}), ("/api/run", {"world": "diary", "job": 0, "agent": "stand-in"}),
                           ("/api/fix", {"case": "../secret", "rule": "x"}), ("/api/fix", []), ("/api/else", {})):
            code, answer = self.ask(path, body)
            self.assertEqual(code, 409)
            self.assertTrue(answer["why"])

    def test_other_websites_are_refused(self):
        body = {"world": "desk", "job": 0, "agent": "stand-in"}
        self.assertEqual(self.ask("/api/run", body, **{"Content-Type": "text/plain"})[0], 403)
        self.assertEqual(self.ask("/api/run", body, Host="evil.example")[0], 403)
        self.assertEqual(self.ask("/api/now", Host="evil.example")[0], 403)

    def test_files_outside_the_site_stay_private(self):
        for path in ("/../rewind/server.py", "/cases/../../../package.json", "/%2e%2e/rewind/server.py", "/C:/Windows/win.ini", "//C:/Windows/win.ini", "/D:/x"):
            self.assertEqual(self.ask(path)[0], 404, path)


if __name__ == "__main__":
    unittest.main()
