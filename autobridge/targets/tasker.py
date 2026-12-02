"""Compiler Tasker (Android).

Menghasilkan XML ekspor Tasker yang DISIMPLIFIKASI (v0.1 eksperimental):
Tasker punya skema internal yang panjang dan bergantung versi. XML ini
mengikuti pola umum ekspor Tasker; kalau impor gagal, pakai sebagai
panduan pembuatan manual. Sama seperti MacroDroid: degradasi, bukan gagal.
"""

from __future__ import annotations

from ..ir import AutomationIR


def compile(ir: AutomationIR) -> str:
    trigger_xml = _trigger_xml(ir)
    actions_xml = "\n".join(_action_xml(a, i) for i, a in enumerate(ir.actions))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!-- AutoBridge v0.1 — {ir.name} : {ir.description} -->
<!-- EKSPERIMENTAL: skema Tasker bergantung versi. Uji impor sebelum dipakai. -->
<TaskerData sr="" wi="1">
  <Task sr="task{ir.name.replace('-', '')}">
    <cdate>0</cdate>
    <edate>0</edate>
    <id>0</id>
    <nme>{ir.name}</nme>
    {trigger_xml}
    <Action sr="act0" ve="7">
{actions_xml}
    </Action>
  </Task>
</TaskerData>
"""


def _trigger_xml(ir: AutomationIR) -> str:
    t = ir.trigger
    p = t.params
    if t.type == "sms_received":
        sender = p.get("sender_contains", "")
        return f"""    <Event sr="con0" ve="2">
      <code>548</code><!-- Received Text -->
      <Arg sr="arg0" ve="3"><val>{sender}</val></Arg>
    </Event>"""
    if t.type == "notification":
        app = p.get("app_package", "")
        title = p.get("title_contains", "")
        return f"""    <Event sr="con0" ve="2">
      <code>461</code><!-- Notification -->
      <Arg sr="arg0" ve="3"><val>{app}</val></Arg>
      <Arg sr="arg1" ve="3"><val>{title}</val></Arg>
    </Event>"""
    if t.type == "time":
        every = p.get("every_minutes")
        if every:
            return f"""    <Event sr="con0" ve="2">
      <code>307</code><!-- Time Every Minutes -->
      <Arg sr="arg0" ve="3"><val>{int(every)}</val></Arg>
    </Event>"""
        cron = p.get("cron", "0 7 * * *")
        minute, hour = (cron.split() + ["*", "*"])[:2]
        return f"""    <Event sr="con0" ve="2">
      <code>305</code><!-- Time -->
      <Arg sr="arg0" ve="3"><val>{hour}</val></Arg>
      <Arg sr="arg1" ve="3"><val>{minute}</val></Arg>
    </Event>"""
    if t.type == "wifi_connected":
        return f"""    <State sr="con0" ve="2">
      <code>307</code><!-- Wifi Connected -->
      <Arg sr="arg0" ve="3"><val>{p.get('ssid', '')}</val></Arg>
    </State>"""
    return f"""    <!-- TODO: trigger '{t.type}' belum didukung compiler Tasker -->"""


def _action_xml(a, i: int) -> str:
    p = a.params
    indent = "      "
    if a.type == "notify":
        return f"""{indent}<code>550</code><!-- Notify -->
{indent}<Arg sr="arg0" ve="3"><val>{p.get('title', 'AutoBridge')}</val></Arg>
{indent}<Arg sr="arg1" ve="3"><val>{p.get('body', '')}</val></Arg>"""
    if a.type == "send_telegram":
        return f"""{indent}<code>118</code><!-- HTTP Request -> Telegram sendMessage -->
{indent}<Arg sr="arg0" ve="3"><val>https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/sendMessage</val></Arg>
{indent}<Arg sr="arg3" ve="3"><val>chat_id={p.get('chat_id', '')}&amp;text={p.get('text', '')}</val></Arg>"""
    if a.type == "http_request":
        return f"""{indent}<code>118</code><!-- HTTP Request -->
{indent}<Arg sr="arg0" ve="3"><val>{p.get('url', '')}</val></Arg>
{indent}<Arg sr="arg2" ve="3"><val>{p.get('method', 'GET')}</val></Arg>"""
    if a.type == "save_file":
        return f"""{indent}<code>412</code><!-- Write File -->
{indent}<Arg sr="arg0" ve="3"><val>{p.get('path', '')}</val></Arg>
{indent}<Arg sr="arg1" ve="3"><val>{p.get('content_template', '')}</val></Arg>"""
    if a.type == "toggle_wifi":
        state = "1" if p.get("state", "on") == "on" else "0"
        return f"""{indent}<code>433</code><!-- WiFi -->
{indent}<Arg sr="arg0" ve="3"><val>{state}</val></Arg>"""
    if a.type == "set_volume":
        return f"""{indent}<code>250</code><!-- Volume -->
{indent}<Arg sr="arg0" ve="3"><val>{int(p.get('level', 50))}</val></Arg>"""
    if a.type == "wait":
        return f"""{indent}<code>30</code><!-- Wait -->
{indent}<Arg sr="arg0" ve="3"><val>{int(p.get('seconds', 1))}</val></Arg>"""
    return f"""{indent}<!-- TODO: action '{a.type}' belum didukung compiler Tasker -->"""
