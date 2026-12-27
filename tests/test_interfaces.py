import hashlib
import http.client
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from claimpier import Auditor, ModelError
from claimpier.cli import markdown
from claimpier.model import MODELS, LocalNLI, Spec, download, verify
from claimpier.server import _ASSETS, create_server

CASE = {"answer": "这是文档 [1]。", "sources": [{"id": "1", "text": "这是文档。"}]}
ROOT = Path(__file__).resolve().parents[1]


class CommandTests(unittest.TestCase):
    def cli(self, command, content, *extra):
        return subprocess.run(
            [sys.executable, "-m", "claimpier", command, "--model", "rules", *extra],
            cwd=ROOT,
            input=content,
            capture_output=True,
            encoding="utf-8",
            timeout=20,
            check=False,
        )

    def test_audit_status_and_utf8(self):
        result = self.cli("audit", json.dumps(CASE), "--strict")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("这是文档", result.stdout)
        self.assertEqual(json.loads(result.stdout)["summary"]["verified"], 1)

    def test_strict_vs_default(self):
        raw = json.dumps({**CASE, "answer": "Unrelated."})
        self.assertEqual(self.cli("audit", raw).returncode, 0)
        self.assertEqual(self.cli("audit", raw, "--strict").returncode, 1)
        self.assertEqual(self.cli("audit", "bad", "--strict").returncode, 2)

    def test_batch_separates_reports_and_summary(self):
        raw = json.dumps(CASE) + "\n\n" + json.dumps({**CASE, "answer": "Other."})
        result = self.cli("batch", raw, "--strict")
        self.assertEqual(result.returncode, 1)
        self.assertEqual([json.loads(s)["line"] for s in result.stdout.splitlines()], [1, 3])
        self.assertEqual(json.loads(result.stderr)["cases"], 2)
        self.assertEqual(json.loads(result.stderr)["needs_review"], 1)

    def test_reports_invalid_line_number(self):
        raw = json.dumps(CASE) + "\n{\n"
        result = self.cli("batch", raw)
        self.assertEqual(result.returncode, 2)
        self.assertIn("line 2", result.stderr)
        self.assertEqual(self.cli("batch", "\n").returncode, 2)

    def test_markdown_neutralizes_markup(self):
        payload = {
            "answer": "<script> [1].",
            "sources": [{"id": "1", "title": "*[link](x)", "text": "<script>."}],
        }
        doc = markdown(Auditor("rules").audit(payload))
        self.assertNotIn("<script>", doc)
        self.assertNotIn("[link](x)", doc)
        self.assertIn(
            "ClaimPier", self.cli("audit", json.dumps(CASE), "--format", "markdown").stdout
        )


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.auditor = Auditor("rules")
        cls.server = create_server(cls.auditor, 0)
        cls.worker = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.worker.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.worker.join(5)

    def request(self, path, body=None, **headers):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        try:
            method = "GET" if body is None else "POST"
            if method == "POST":
                headers.setdefault("Content-Type", "application/json")
            conn.request(method, path, body, headers)
            response = conn.getresponse()
            return response.status, response.headers, response.read()
        finally:
            conn.close()

    def test_page_and_api_contract(self):
        status, headers, html = self.request("/?lang=zh")
        self.assertEqual(status, 200)
        self.assertIn(b"ClaimPier", html)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertIn("connect-src 'self'", headers["Content-Security-Policy"])
        self.assertEqual(json.loads(self.request("/api/health")[2])["model"], "rules")
        status, _, raw = self.request("/api/audit", json.dumps(CASE))
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw), self.auditor.audit(CASE))

    def test_every_route_serves_its_bundled_asset(self):
        for path, (filename, mime) in _ASSETS.items():
            with self.subTest(path=path):
                status, headers, raw = self.request(path)
                self.assertEqual(status, 200)
                self.assertEqual(headers.get_content_type(), mime)
                self.assertEqual(raw, (ROOT / "claimpier" / "web" / filename).read_bytes())

    def test_model_error_does_not_leak_text_or_hold_the_gate(self):
        with patch.object(self.auditor, "audit", side_effect=ModelError("private detail")):
            status, _, body = self.request("/api/audit", json.dumps(CASE))
        self.assertEqual(status, 500)
        self.assertNotIn(b"private detail", body)
        self.assertEqual(self.request("/api/audit", json.dumps(CASE))[0], 200)

    def test_unknown_paths_and_bad_requests(self):
        self.assertEqual(self.request("/server.py")[0], 404)
        self.assertEqual(self.request("/other", "{}")[0], 404)
        self.assertEqual(self.request("/api/audit", "{")[0], 400)
        self.assertEqual(self.request("/api/audit", b"\x80")[0], 400)
        self.assertEqual(self.request("/api/audit", "[]")[0], 422)
        self.assertEqual(self.request("/api/audit", "{}", **{"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.request("/api/audit", "{}", **{"Content-Length": "2000000"})[0], 413)

    def test_only_local_origins(self):
        self.assertEqual(self.request("/", Host="example.org")[0], 403)
        self.assertEqual(self.request("/api/audit", "{}", Origin="https://example.org")[0], 403)
        self.assertEqual(self.request("/api/audit", "{}", Origin="null")[0], 403)

    def test_one_job_at_a_time(self):
        entered = threading.Event()
        resume = threading.Event()
        real = self.auditor.audit

        def hold(data):
            entered.set()
            resume.wait(5)
            return real(data)

        with patch.object(self.auditor, "audit", side_effect=hold):
            first = threading.Thread(target=self.request, args=("/api/audit", json.dumps(CASE)))
            first.start()
            try:
                self.assertTrue(entered.wait(3))
                self.assertEqual(self.request("/api/audit", json.dumps(CASE))[0], 429)
                self.assertEqual(self.request("/api/health")[0], 200)
            finally:
                resume.set()
                first.join(5)
        self.assertEqual(self.request("/api/audit", json.dumps(CASE))[0], 200)


class ModelStoreTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        env = patch.dict(os.environ, CLAIMPIER_HOME=tmp.name)
        env.start()
        self.addCleanup(env.stop)
        self.files = [b"complete token data", b"complete weight data"]
        model = Spec(
            "Tiny",
            "owner/tiny",
            "abc",
            hashlib.sha256(self.files[1]).hexdigest(),
            hashlib.sha256(self.files[0]).hexdigest(),
        )
        registry = patch.dict(MODELS, tiny=model)
        registry.start()
        self.addCleanup(registry.stop)

    def test_missing_model_never_triggers_network(self):
        with patch("urllib.request.urlopen") as get:
            with self.assertRaises(ModelError):
                LocalNLI("tiny")
            get.assert_not_called()

    def test_native_errors_use_a_stable_message(self):
        model = LocalNLI.__new__(LocalNLI)
        with (
            patch.object(model, "_predict", side_effect=RuntimeError("raw content")),
            self.assertRaisesRegex(ModelError, "could not score") as raised,
        ):
            model.predict("source", "claim")
        self.assertNotIn("raw content", str(raised.exception))

    def test_partial_or_corrupt_download_is_never_installed(self):
        cache = self.home / "tiny"
        cache.mkdir()
        path = cache / "tokenizer.json"
        path.write_bytes(b"previous file")
        with (
            patch("urllib.request.urlopen", return_value=io.BytesIO(b"partial")),
            self.assertRaises(ModelError),
        ):
            download("tiny", lambda m: None)
        self.assertEqual(path.read_bytes(), b"previous file")
        self.assertFalse(verify("tiny"))
        self.assertEqual(list(cache.glob("*.part")), [])

    def test_successful_download_is_reused(self):
        with patch("urllib.request.urlopen", side_effect=map(io.BytesIO, self.files)) as get:
            download("tiny", lambda m: None)
            download("tiny", lambda m: None)
            self.assertTrue(verify("tiny"))
            self.assertEqual(get.call_count, 2)
