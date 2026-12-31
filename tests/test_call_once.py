import contextlib
import io
import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

from scripts import call_once

KEY = "test-key-not-real-0123456789"
SUCCESS = {
    "status": "completed",
    "model": "gemini-helium",
    "usage": {"total_tokens": 20, "total_input_tokens": 8, "total_output_tokens": 12},
    "steps": [
        {"type": "thought", "signature": "abc"},
        {"type": "model_output", "content": [{"type": "text", "text": "안녕하세요."}]},
    ],
}


class FakeApi(BaseHTTPRequestHandler):
    status, body, seen = 200, "", {}

    def do_POST(self):
        length = int(self.headers["Content-Length"])
        FakeApi.seen = {"headers": dict(self.headers), "body": json.loads(self.rfile.read(length))}
        data = FakeApi.body.encode("utf-8")
        self.send_response(FakeApi.status)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


class CallOnceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), FakeApi)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}/"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def call(self, status=200, body="", key=KEY, url=None):
        FakeApi.status, FakeApi.body = status, body
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch.dict(os.environ, {"AI_API_KEY": key}),
            mock.patch.object(call_once, "API_URL", url or self.url),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            code = call_once.main()
        return code, out.getvalue(), err.getvalue()

    def test_success_prints_status_and_raw_body(self):
        raw = json.dumps(SUCCESS, ensure_ascii=False, indent=2)
        code, out, _ = self.call(body=raw)
        self.assertEqual(code, 0)
        self.assertIn("[상태 코드] 200", out)
        self.assertIn(raw, out)
        self.assertIn("모델: gemini-helium", out)
        self.assertIn("토큰: 입력 8, 출력 12, 합계 20", out)
        self.assertIn("답변: 안녕하세요.", out)

    def test_key_travels_in_header_and_is_never_printed(self):
        code, out, err = self.call(status=400, body=f'{{"error": "bad key {KEY}"}}')
        self.assertEqual(code, 1)
        self.assertEqual(FakeApi.seen["headers"]["X-Goog-Api-Key"], KEY)
        self.assertNotIn(KEY, json.dumps(FakeApi.seen["body"]))
        self.assertNotIn(KEY, out + err)
        self.assertIn("<AI_API_KEY>", out)

    def test_request_is_not_stored_and_has_own_user_agent(self):
        self.call(body=json.dumps(SUCCESS))
        self.assertIs(FakeApi.seen["body"]["store"], False)
        self.assertNotIn("Python-urllib", FakeApi.seen["headers"]["User-Agent"])

    def test_error_status_keeps_body_and_adds_hint(self):
        for status, hint in call_once.HINTS.items():
            with self.subTest(status=status):
                code, out, err = self.call(status=status, body='[{"error": {"message": "reason"}}]')
                self.assertEqual(code, 1)
                self.assertIn(f"[상태 코드] {status}", out)
                self.assertIn("reason", out)
                self.assertIn(hint, err)

    def test_missing_or_broken_key_stops_before_calling(self):
        for key in ("", "   ", "abc def", "한글키", "abc\ndef"):
            with self.subTest(key=key):
                FakeApi.seen = {}
                code, _, err = self.call(key=key)
                self.assertEqual(code, 2)
                self.assertIn("AI_API_KEY", err)
                self.assertEqual(FakeApi.seen, {})

    def test_no_connection_is_reported(self):
        code, _, err = self.call(url="http://127.0.0.1:9/")
        self.assertEqual(code, 1)
        self.assertIn("응답을 받지 못했습니다", err)

    def test_unexpected_success_body_does_not_crash(self):
        for body in ("not json", "[]", '{"steps": null, "usage": null}'):
            with self.subTest(body=body):
                self.assertEqual(self.call(body=body)[0], 0)


if __name__ == "__main__":
    unittest.main()
