"""Compiler MacroDroid (Android).

Menghasilkan XML ekspor MacroDroid yang DISIMPLIFIKASI (v0.1 eksperimental):
struktur trigger/action mengikuti pola umum ekspor MacroDroid, tetapi
MacroDroid punya skema internal yang panjang dan bergantung versi.
Uji impor dulu; kalau gagal, pakai nilai XML ini sebagai panduan
pembuatan manual di aplikasi.
"""

from __future__ import annotations

import uuid

from ..ir import AutomationIR


def compile(ir: AutomationIR) -> str:
    trigger_xml = _trigger_xml(ir)
    actions_xml = "\n".join(_action_xml(a, i) for i, a in enumerate(ir.actions))
    guid = str(uuid.uuid4())
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!-- AutoBridge v0.1 — {ir.name} : {ir.description} -->
<!-- EKSPERIMENTAL: skema MacroDroid bergantung versi. Uji impor sebelum dipakai. -->
<MacroDroidMacro version="1" guid="{guid}">
  <Name>{ir.name}</Name>
  <Enabled>true</Enabled>
  {trigger_xml}
  <Actions>
{actions_xml}
  </Actions>
</MacroDroidMacro>
"""


def _trigger_xml(ir: AutomationIR) -> str:
    t = ir.trigger
    p = t.params
    if t.type == "sms_received":
        sender = p.get("sender_contains", "")
        return f"""  <Trigger class="TriggerSMS">
    <SenderFilter>{sender}</SenderFilter>
  </Trigger>"""
    if t.type == "notification":
        app = p.get("app_package", "")
        title = p.get("title_contains", "")
        return f"""  <Trigger class="TriggerNotification">
    <AppPackage>{app}</AppPackage>
    <TextMatch>{title}</TextMatch>
  </Trigger>"""
    if t.type == "time":
        every = p.get("every_minutes")
        if every:
            return f"""  <Trigger class="TriggerRegularInterval">
    <IntervalMinutes>{int(every)}</IntervalMinutes>
  </Trigger>"""
        return """  <Trigger class="TriggerDayOfWeekTime">
    <!-- TODO: atur jam manual di aplikasi -->
  </Trigger>"""
    if t.type == "wifi_connected":
        return f"""  <Trigger class="TriggerWifiState">
    <SSID>{p.get('ssid', '')}</SSID>
    <State>Connected</State>
  </Trigger>"""
    return f"""  <!-- TODO: trigger '{t.type}' belum didukung compiler MacroDroid -->
"""


def _action_xml(a, i: int) -> str:
    p = a.params
    indent = "    "
    if a.type == "notify":
        return f"""{indent}<Action class="ActionDisplayNotification">
{indent}  <Title>{p.get('title', 'AutoBridge')}</Title>
{indent}  <Message>{p.get('body', '')}</Message>
{indent}</Action>"""
    if a.type == "send_telegram":
        return f"""{indent}<Action class="ActionHttpUrl">
{indent}  <!-- Telegram sendMessage -->
{indent}  <Url>https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/sendMessage</Url>
{indent}  <PostData>chat_id={p.get('chat_id', '')}&amp;text={p.get('text', '')}</PostData>
{indent}</Action>"""
    if a.type == "http_request":
        return f"""{indent}<Action class="ActionHttpUrl">
{indent}  <Url>{p.get('url', '')}</Url>
{indent}  <Method>{p.get('method', 'GET')}</Method>
{indent}</Action>"""
    if a.type == "save_file":
        return f"""{indent}<Action class="ActionWriteFile">
{indent}  <Path>{p.get('path', '')}</Path>
{indent}  <Content>{p.get('content_template', '')}</Content>
{indent}</Action>"""
    if a.type == "toggle_wifi":
        state = "Enable" if p.get("state", "on") == "on" else "Disable"
        return f"""{indent}<Action class="ActionWifi">
{indent}  <State>{state}</State>
{indent}</Action>"""
    if a.type == "set_volume":
        return f"""{indent}<Action class="ActionVolume">
{indent}  <Level>{int(p.get('level', 50))}</Level>
{indent}</Action>"""
    if a.type == "wait":
        return f"""{indent}<Action class="ActionWait">
{indent}  <Seconds>{int(p.get('seconds', 1))}</Seconds>
{indent}</Action>"""
    return f"""{indent}<!-- TODO: action '{a.type}' belum didukung compiler MacroDroid -->"""
