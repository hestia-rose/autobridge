"""Compiler Apple Shortcuts (macOS/iOS).

Menghasilkan plist XML Shortcuts yang DISIMPLIFIKASI (eksperimental):
format .shortcut milik Apple kompleks dan bergantung versi OS. Output
ini kerangka WFWorkflow dengan action umum (URL, Get Contents of URL,
Show Notification, Run Shell Script, Wait). Uji impor dulu di app
Shortcuts; kalau gagal, pakai sebagai panduan susunan action manual.
"""

from __future__ import annotations

from ..ir import AutomationIR


def compile(ir: AutomationIR) -> str:
    actions_xml = "\n".join(_action_plist(a) for a in ir.actions)
    trigger_note = _trigger_note(ir)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <!-- AutoBridge v0.1 — {ir.name} : {ir.description} -->
  <!-- EKSPERIMENTAL: format Shortcuts bergantung versi OS. -->
  <!-- {trigger_note} -->
  <key>WFWorkflowName</key>
  <string>{ir.name}</string>
  <key>WFWorkflowActions</key>
  <array>
{actions_xml}
  </array>
</dict>
</plist>
"""


def _trigger_note(ir: AutomationIR) -> str:
    t = ir.trigger
    if t.type == "time":
        cron = t.params.get("cron") or f"tiap {t.params.get('every_minutes', '?')} menit"
        return f"Pemicu waktu '{cron}' — atur via Automator/launchd di Mac, atau Personal Automation di iOS."
    return f"Pemicu '{t.type}' — atur Personal Automation di iOS, atau panggil manual dari Mac."


def _action_plist(a) -> str:
    p = a.params
    if a.type == "http_request":
        return f"""    <dict>
      <key>WFWorkflowActionIdentifier</key>
      <string>is.workflow.actions.geturlcontent</string>
      <key>WFWorkflowActionParameters</key>
      <dict>
        <key>WFURL</key><string>{p.get('url', '')}</string>
      </dict>
    </dict>"""
    if a.type == "notify":
        return f"""    <dict>
      <key>WFWorkflowActionIdentifier</key>
      <string>is.workflow.actions.notification</string>
      <key>WFWorkflowActionParameters</key>
      <dict>
        <key>WFNotificationActionTitle</key><string>{p.get('title', 'AutoBridge')}</string>
        <key>WFNotificationActionBody</key><string>{p.get('body', '')}</string>
      </dict>
    </dict>"""
    if a.type == "run_command":
        return f"""    <dict>
      <key>WFWorkflowActionIdentifier</key>
      <string>is.workflow.actions.runshellscript</string>
      <key>WFWorkflowActionParameters</key>
      <dict>
        <key>Script</key><string>{p.get('command', '')}</string>
      </dict>
    </dict>"""
    if a.type == "save_file":
        return f"""    <dict>
      <key>WFWorkflowActionIdentifier</key>
      <string>is.workflow.actions.documentpicker.save</string>
      <key>WFWorkflowActionParameters</key>
      <dict>
        <key>WFFileDestinationPath</key><string>{p.get('path', '')}</string>
      </dict>
    </dict>"""
    if a.type == "wait":
        return f"""    <dict>
      <key>WFWorkflowActionIdentifier</key>
      <string>is.workflow.actions.delay</string>
      <key>WFWorkflowActionParameters</key>
      <dict>
        <key>WFDelayTime</key><real>{p.get('seconds', 1)}</real>
      </dict>
    </dict>"""
    return f"""    <!-- TODO: action '{a.type}' belum didukung compiler Shortcuts — susun manual di app Shortcuts -->"""
