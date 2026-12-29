import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import call, patch

import notifier


def event(number, kind="reset"):
    return {
        "id": str(number), "kind": kind, "announcedAt": f"2026-01-0{number}T18:30:00Z",
        "textZh": f"重置 {number}", "text": "Quota reset", "quoteText": None,
        "scope": "全部用户", "url": f"https://x.com/example/status/{number}", "sameWave": False,
    }


class NotifierTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.state = Path(directory) / "state.json"
        self.args = ["--state", str(self.state)]
        self.enterContext(patch.dict(os.environ, ALLOWED_KINDS="reset,preview"))
        self.items = [event(4, "partial"), event(3, "preview"), event(1), event(2)]
        self.enterContext(patch("notifier.fetch_items", return_value=self.items))
        self.send = self.enterContext(patch("notifier.send"))

    def test_rsc(self):
        items = [dict(event(1), text='quote "x" ]\n'), event(2)]
        payload = 'a:["$",1,' + json.dumps({"items": items}) + ']'
        html = "".join(
            f"<script>self.__next_f.push([1,{json.dumps(chunk)}])</script>"
            for chunk in (payload[:40], payload[40:])
        )
        self.assertEqual(notifier.parse_items(html), items)

    def test_baseline(self):
        notifier.main(self.args)
        self.assertEqual(json.loads(self.state.read_text())["seen_ids"], ["1", "2", "3"])
        self.send.assert_not_called()

    @patch.dict(os.environ, ALLOWED_KINDS="partial, preview")
    def test_empty_baseline_and_filter(self):
        self.state.write_text('{"seen_ids":[]}')
        notifier.main(self.args)
        self.assertEqual(json.loads(self.state.read_text())["seen_ids"], ["3", "4"])
        self.send.assert_not_called()

    def test_incremental(self):
        self.state.write_text('{"seen_ids":["1"]}')
        notifier.main(self.args)
        notifier.main(self.args)
        self.assertEqual(self.send.call_args_list, [
            call(notifier.markdown(event(2))), call(notifier.markdown(event(3, "preview")))
        ])

    def test_failure(self):
        self.state.write_text('{"seen_ids":["1"]}')
        self.send.side_effect = [None, RuntimeError()]
        with self.assertRaises(RuntimeError):
            notifier.main(self.args)
        self.assertEqual(json.loads(self.state.read_text())["seen_ids"], ["1", "2"])

    @patch("builtins.print")
    def test_dry_run(self, output):
        notifier.main(self.args + ["--dry-run"])
        self.assertEqual(output.call_count, 3)
        self.send.assert_not_called()
        self.assertFalse(self.state.exists())

    @patch("builtins.print")
    def test_latest(self, output):
        self.state.write_text('{"seen_ids":["3"]}')
        notifier.main(self.args + ["--test-latest", "--dry-run"])
        latest = notifier.markdown(event(3, "preview"))
        output.assert_called_once_with(latest)
        self.send.assert_not_called()
        notifier.main(self.args + ["--test-latest"])
        self.send.assert_called_once_with(latest)
        self.assertEqual(self.state.read_text(), '{"seen_ids":["3"]}')

    def test_markdown(self):
        item = dict(event(1, "partial"), sameWave=True, textZh="中文" * 2000)
        content = notifier.markdown(item)
        self.assertLessEqual(len(content.encode()), 4096)
        for part in ("部分重置（同一次重置后续）", "2026-01-02 02:30", "全部用户", "中文", "…",
                     "在 X 查看原帖", item["url"], "打开重置雷达", notifier.RADAR_URL):
            self.assertIn(part, content)
        self.assertIn("Quota reset", notifier.markdown(dict(item, textZh=None)))


class WebhookTests(unittest.TestCase):
    @patch.dict(os.environ, WECOM_WEBHOOK_URL="https://example.invalid/")
    @patch("notifier.urlopen")
    def test_response(self, urlopen):
        response = urlopen.return_value.__enter__.return_value
        response.status = 200
        response.read.return_value = b'{"errcode":1}'
        with self.assertRaises(RuntimeError):
            notifier.send("test")
        response.read.return_value = b'{"errcode":0}'
        response.status = 201
        with self.assertRaises(RuntimeError):
            notifier.send("test")
        response.status = 200
        notifier.send("test")
        self.assertEqual(json.loads(urlopen.call_args.args[0].data),
                         {"msgtype": "markdown", "markdown": {"content": "test"}})
