import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import backup


class SearchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.cp = root / "cursor.json"
        self.out = root / "posts.jsonl"
        args = ["backup.py", "--provider", "blipbird", "--max-months", "1", "--sleep", "0",
                "--db", str(root / "db"), "--out", str(self.out), "--checkpoint", str(self.cp)]
        argv = patch.object(sys, "argv", args)
        argv.start()
        self.addCleanup(argv.stop)

    @patch.dict(os.environ, {"BLIPBIRD_API_KEY": "new", "X_API_KEY": "old"}, clear=True)
    @patch("backup.requests.get")
    def test_pages_and_resume(self, get):
        page = Mock(status_code=200)
        page.json.side_effect = [
            {"tweets": [{"id": "1"}], "has_next_page": True, "next_cursor": "next"},
            {"tweets": [{"id": "1"}, {"id": "2"}], "has_next_page": False},
        ]
        get.return_value = page
        self.assertEqual(backup.main(), 0)
        self.assertEqual(get.call_args.args[0], "https://api.blipbird.com/twitter/tweet/advanced_search")
        self.assertEqual(get.call_args.kwargs["headers"], {"X-API-Key": "new"})
        self.assertFalse(get.call_args.kwargs["allow_redirects"])
        self.assertEqual(get.call_args.kwargs["params"]["cursor"], "next")
        self.assertEqual(len(self.out.read_text().splitlines()), 2)
        self.assertEqual(json.loads(self.cp.read_text())["provider"], "blipbird")
        self.assertEqual(backup.main(), 0)
        self.assertEqual(get.call_count, 2)

    @patch.dict(os.environ, {"TWITTERAPI_IO_KEY": "old", "X_API_KEY": "old"}, clear=True)
    @patch("backup.requests.get")
    def test_reject_missing_key_and_foreign_cursor(self, get):
        self.assertEqual(backup.main(), 2)
        os.environ["BLIPBIRD_API_KEY"] = "new"
        self.cp.write_text('{"cursor":"legacy"}')
        self.assertEqual(backup.main(), 2)
        get.assert_not_called()

    @patch.dict(os.environ, {"BLIPBIRD_API_KEY": "new"}, clear=True)
    @patch("backup.requests.get")
    def test_stops_on_cursor_loop(self, get):
        get.return_value.status_code = 200
        get.return_value.json.return_value = {"tweets": [], "has_next_page": True, "next_cursor": "repeat"}
        self.assertEqual(backup.main(), 1)
        self.assertEqual(get.call_count, 2)
        self.assertEqual(json.loads(self.cp.read_text())["cursor"], "repeat")
