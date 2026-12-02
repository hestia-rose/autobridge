"""Tes Fase 2-3: compiler baru (tasker, nodered, systemd, shortcuts) + reverse compiler."""

from __future__ import annotations

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from autobridge.ir import AutomationIR
from autobridge import targets
from autobridge.reverse import import_automation, roundtrip_equal, semantic_key


def _ir():
    return AutomationIR.from_dict({
        "name": "fase-test",
        "description": "tes fase 2-3",
        "trigger": {"type": "time", "params": {"every_minutes": 10}},
        "actions": [
            {"type": "http_request", "params": {"url": "https://x.test/api", "method": "GET"}},
            {"type": "send_telegram", "params": {"chat_id": "123", "text": "halo"}},
            {"type": "save_file", "params": {"path": "log.txt", "content_template": "{now}"}},
        ],
    })


class TestNewCompilers(unittest.TestCase):
    def test_all_8_targets_produce_output(self):
        ir = _ir()
        self.assertEqual(len(targets.TARGETS), 8)
        for t in targets.TARGETS:
            code = targets.compile_to(ir, t)
            self.assertTrue(code.strip(), f"target {t} kosong")

    def test_tasker_content(self):
        code = targets.compile_to(_ir(), "tasker")
        self.assertIn("<TaskerData", code)
        self.assertIn("fase-test", code)

    def test_nodered_valid_structure(self):
        data = json.loads(targets.compile_to(_ir(), "nodered"))
        flows = data["flows"]
        types = [n["type"] for n in flows]
        self.assertIn("inject", types)
        self.assertIn("http request", types)
        self.assertIn("function", types)  # telegram
        self.assertIn("file", types)

    def test_systemd_installer(self):
        code = targets.compile_to(_ir(), "systemd")
        self.assertIn("fase-test.service", code)
        self.assertIn("fase-test.timer", code)
        self.assertIn("OnUnitActiveSec=600s", code)
        self.assertIn("systemctl enable --now fase-test.timer", code)

    def test_systemd_cron(self):
        ir = AutomationIR.from_dict({
            "name": "cron-test", "description": "",
            "trigger": {"type": "time", "params": {"cron": "0 7 * * *"}},
            "actions": [{"type": "notify", "params": {"title": "t", "body": "b"}}],
        })
        code = targets.compile_to(ir, "systemd")
        self.assertIn("OnCalendar=*-*-* 07:00:00", code)

    def test_shortcuts_plist(self):
        code = targets.compile_to(_ir(), "shortcuts")
        self.assertIn("<plist", code)
        self.assertIn("WFWorkflowName", code)


class TestReverse(unittest.TestCase):
    def test_import_macrodroid(self):
        ir = _ir()
        xml = targets.compile_to(ir, "macrodroid")
        from autobridge.reverse import from_macrodroid_xml
        back = from_macrodroid_xml(xml)
        self.assertEqual(back.trigger.type, "time")
        self.assertEqual(back.trigger.params["every_minutes"], 10)
        self.assertEqual([a.type for a in back.actions], ["http_request", "send_telegram", "save_file"])

    def test_import_n8n(self):
        ir = _ir()
        code = targets.compile_to(ir, "n8n")
        from autobridge.reverse import from_n8n_json
        back = from_n8n_json(json.loads(code))
        self.assertEqual(back.trigger.type, "time")
        self.assertEqual([a.type for a in back.actions], ["http_request", "send_telegram", "save_file"])

    def test_roundtrip_macrodroid(self):
        self.assertTrue(roundtrip_equal(_ir(), "macrodroid"))

    def test_roundtrip_n8n(self):
        self.assertTrue(roundtrip_equal(_ir(), "n8n"))

    def test_roundtrip_nodered(self):
        # nodered reverse: trigger inject repeat "every 10 minutes"
        self.assertTrue(roundtrip_equal(_ir(), "nodered"))

    def test_import_unknown_format(self):
        from autobridge.ir import IRError
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write("ini bukan automation")
            path = f.name
        with self.assertRaises(IRError):
            import_automation(path)
        os.unlink(path)

    def test_semantic_key(self):
        k = semantic_key(_ir())
        self.assertEqual(k["trigger"], "time")
        self.assertEqual(k["actions"], ["http_request", "send_telegram", "save_file"])


class TestGallery(unittest.TestCase):
    def test_gallery_all_compile(self):
        gdir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gallery")
        files = [f for f in os.listdir(gdir) if f.endswith(".json")]
        self.assertGreaterEqual(len(files), 3)
        for f in files:
            ir = AutomationIR.from_json_file(os.path.join(gdir, f))
            for t in targets.TARGETS:
                code = targets.compile_to(ir, t)
                self.assertTrue(code.strip(), f"{f} -> {t} kosong")


if __name__ == "__main__":
    unittest.main()
