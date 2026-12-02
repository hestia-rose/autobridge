"""Tes AutoBridge: IR, parser offline, compiler. Jalankan: python -m unittest discover -s tests -v"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from autobridge.ir import Action, AutomationIR, IRError, Trigger
from autobridge.offline_parser import parse_prompt
from autobridge import targets


class TestIR(unittest.TestCase):
    def test_valid_ir(self):
        ir = AutomationIR(
            name="test",
            description="tes",
            trigger=Trigger(type="manual"),
            actions=[Action(type="notify", params={"title": "a", "body": "b"})],
        )
        ir.validate()  # tidak raise

    def test_invalid_trigger(self):
        ir = AutomationIR(name="x", description="", trigger=Trigger(type="ngasal"),
                          actions=[Action(type="notify")])
        with self.assertRaises(IRError):
            ir.validate()

    def test_invalid_action(self):
        ir = AutomationIR(name="x", description="", trigger=Trigger(type="manual"),
                          actions=[Action(type="ngasal")])
        with self.assertRaises(IRError):
            ir.validate()

    def test_empty_actions(self):
        ir = AutomationIR(name="x", description="", trigger=Trigger(type="manual"), actions=[])
        with self.assertRaises(IRError):
            ir.validate()

    def test_bad_name(self):
        ir = AutomationIR(name="nama aneh!!", description="", trigger=Trigger(type="manual"),
                          actions=[Action(type="notify")])
        with self.assertRaises(IRError):
            ir.validate()

    def test_from_dict_roundtrip(self):
        data = {
            "name": "rt",
            "description": "roundtrip",
            "trigger": {"type": "time", "params": {"every_minutes": 5}},
            "actions": [{"type": "notify", "params": {"title": "t", "body": "b"}}],
        }
        ir = AutomationIR.from_dict(data)
        self.assertEqual(ir.to_dict()["name"], "rt")
        self.assertEqual(ir.trigger.params["every_minutes"], 5)


class TestOfflineParser(unittest.TestCase):
    def test_sms_otp(self):
        ir = parse_prompt("kalau ada SMS dari BCA, simpan ke otp.txt terus kabarin aku di Telegram")
        self.assertEqual(ir.trigger.type, "sms_received")
        self.assertEqual(ir.trigger.params.get("sender_contains"), "BCA")
        types = [a.type for a in ir.actions]
        self.assertIn("save_file", types)
        self.assertIn("send_telegram", types)

    def test_interval(self):
        ir = parse_prompt("tiap 30 menit cek https://api.example.com/status")
        self.assertEqual(ir.trigger.type, "time")
        self.assertEqual(ir.trigger.params["every_minutes"], 30)
        self.assertEqual(ir.actions[0].type, "http_request")
        self.assertEqual(ir.actions[0].params["url"], "https://api.example.com/status")

    def test_jam_pagi(self):
        ir = parse_prompt("tiap hari jam 7 pagi beri notifikasi")
        self.assertEqual(ir.trigger.type, "time")
        self.assertEqual(ir.trigger.params["cron"], "0 7 * * *")

    def test_senyap(self):
        ir = parse_prompt("kalau ada notifikasi dari WhatsApp bikin HP senyap")
        self.assertEqual(ir.trigger.type, "notification")
        types = [a.type for a in ir.actions]
        self.assertIn("set_volume", types)
        vol = next(a for a in ir.actions if a.type == "set_volume")
        self.assertEqual(vol.params["level"], 0)

    def test_no_action(self):
        with self.assertRaises(IRError):
            parse_prompt("halo dunia apa kabar")

    def test_glossary_terms_present(self):
        from autobridge.offline_parser import glossary_text
        self.assertIn("GoPay", glossary_text())
        self.assertIn("OTP", glossary_text())


class TestCompilers(unittest.TestCase):
    def _ir(self):
        return AutomationIR.from_dict({
            "name": "unit-test",
            "description": "tes compiler",
            "trigger": {"type": "time", "params": {"every_minutes": 15}},
            "actions": [
                {"type": "notify", "params": {"title": "t", "body": "b"}},
                {"type": "http_request", "params": {"url": "https://x.test", "method": "GET"}},
            ],
        })

    def test_all_targets_produce_output(self):
        ir = self._ir()
        for t in targets.TARGETS:
            code = targets.compile_to(ir, t)
            self.assertTrue(code.strip(), f"target {t} menghasilkan output kosong")

    def test_autohotkey_content(self):
        code = targets.compile_to(self._ir(), "autohotkey")
        self.assertIn("#Requires AutoHotkey v2.0", code)
        self.assertIn("SetTimer MainAction, 900000", code)

    def test_hammerspoon_content(self):
        code = targets.compile_to(self._ir(), "hammerspoon")
        self.assertIn("hs.timer.doEvery(900", code)
        self.assertIn("function mainAction()", code)

    def test_n8n_valid_json(self):
        code = targets.compile_to(self._ir(), "n8n")
        wf = json.loads(code)
        self.assertEqual(wf["name"], "unit-test")
        self.assertTrue(len(wf["nodes"]) >= 3)  # trigger + 2 action

    def test_macrodroid_xml(self):
        code = targets.compile_to(self._ir(), "macrodroid")
        self.assertIn("<MacroDroidMacro", code)
        self.assertIn("<Name>unit-test</Name>", code)

    def test_unknown_action_becomes_todo_not_error(self):
        ir = AutomationIR(name="todo", description="", trigger=Trigger(type="manual"),
                          actions=[Action(type="notify"), Action(type="run_command", params={"command": "ls"})])
        for t in targets.TARGETS:
            code = targets.compile_to(ir, t)  # tidak boleh raise
            self.assertTrue(code.strip())

    def test_invalid_target(self):
        with self.assertRaises(ValueError):
            targets.compile_to(self._ir(), "ngasal")


class TestCLI(unittest.TestCase):
    def test_cli_from_prompt_offline(self):
        from autobridge.cli import main
        with tempfile.TemporaryDirectory() as d:
            rc = main(["kalau ada SMS dari BCA kirim ke Telegram", "--target", "n8n", "-o", d])
            self.assertEqual(rc, 0)
            files = os.listdir(d)
            self.assertEqual(len(files), 1)
            self.assertTrue(files[0].endswith(".n8n.json"))

    def test_cli_from_file(self):
        from autobridge.cli import main
        with tempfile.TemporaryDirectory() as d:
            ir_file = os.path.join(d, "ir.json")
            with open(ir_file, "w") as f:
                json.dump({
                    "name": "cli-file-test",
                    "description": "",
                    "trigger": {"type": "manual"},
                    "actions": [{"type": "notify", "params": {"title": "a", "body": "b"}}],
                }, f)
            rc = main([ir_file, "--target", "all", "-o", d])
            self.assertEqual(rc, 0)
            self.assertEqual(len(os.listdir(d)), 1 + len(targets.TARGETS))  # ir.json + semua output


if __name__ == "__main__":
    unittest.main()
