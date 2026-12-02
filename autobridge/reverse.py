"""Reverse compiler: automation yang sudah ada -> Automation IR.

Didukung (v0.3):
- MacroDroid XML (skema sederhana yang dihasilkan compiler AutoBridge)
- n8n workflow JSON (node yang dihasilkan compiler AutoBridge + umum)

Round-trip: IR -> target -> IR harus identik secara semantik
(trigger.type + urutan action.type sama).
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET

from .ir import Action, AutomationIR, IRError, Trigger


def import_automation(path: str) -> AutomationIR:
    """Deteksi format dari isi file dan impor ke IR."""
    with open(path, encoding="utf-8") as f:
        content = f.read()
    stripped = content.lstrip()
    if stripped.startswith("<?xml") or stripped.startswith("<MacroDroidMacro"):
        return from_macrodroid_xml(content)
    if stripped.startswith("{"):
        data = json.loads(content)
        # n8n: {"nodes": [...]} atau {"flows": [...]} (node-red)
        if "nodes" in data:
            return from_n8n_json(data)
        if "flows" in data:
            return from_nodered_json(data)
    raise IRError("format tidak dikenali — dukungan impor: MacroDroid XML, n8n JSON, Node-RED JSON")


# ---------------------------------------------------------------- MacroDroid

def from_macrodroid_xml(xml_text: str) -> AutomationIR:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise IRError(f"XML MacroDroid tidak bisa diparse: {e}") from e

    name_el = root.find(".//Name")
    name = (name_el.text or "imported").strip() if name_el is not None else "imported"
    name = re.sub(r"[^a-zA-Z0-9_-]", "-", name)

    trigger = _macrodroid_trigger(root)
    actions = _macrodroid_actions(root)
    if not actions:
        raise IRError("tidak ada action di XML MacroDroid")

    return AutomationIR(
        name=name,
        description=f"diimpor dari MacroDroid XML ({name})",
        trigger=trigger,
        actions=actions,
        meta={"source": "reverse-macrodroid"},
    )


def _macrodroid_trigger(root: ET.Element) -> Trigger:
    # cari elemen trigger (class Trigger*) di luar <Actions>
    for el in root.iter():
        cls = el.get("class", "")
        if cls.startswith("Trigger"):
            if "TriggerSMS" in cls:
                sender = el.findtext(".//SenderFilter", "")
                return Trigger(type="sms_received", params={"sender_contains": sender} if sender else {})
            if "TriggerNotification" in cls:
                return Trigger(type="notification", params={
                    "app_package": el.findtext(".//AppPackage", ""),
                    "title_contains": el.findtext(".//TextMatch", ""),
                })
            if "TriggerRegularInterval" in cls:
                mins = el.findtext(".//IntervalMinutes", "15")
                return Trigger(type="time", params={"every_minutes": int(mins or 15)})
            if "TriggerWifiState" in cls:
                ssid = el.findtext(".//SSID", "")
                return Trigger(type="wifi_connected", params={"ssid": ssid} if ssid else {})
            if "TriggerDayOfWeekTime" in cls:
                return Trigger(type="time", params={"cron": "0 7 * * *"})
    return Trigger(type="manual")


def _macrodroid_actions(root: ET.Element) -> list[Action]:
    actions: list[Action] = []
    container = root.find(".//Actions")
    if container is None:
        return actions
    for el in container.findall(".//Action"):
        cls = el.get("class", "")
        if "ActionDisplayNotification" in cls:
            actions.append(Action(type="notify", params={
                "title": el.findtext(".//Title", "AutoBridge"),
                "body": el.findtext(".//Message", ""),
            }))
        elif "ActionHttpUrl" in cls:
            url = el.findtext(".//Url", "")
            if "api.telegram.org" in url:
                post = el.findtext(".//PostData", "")
                chat, text = "", ""
                m = re.search(r"chat_id=([^&]*)", post or "")
                chat = m.group(1) if m else ""
                m = re.search(r"text=(.*)$", post or "")
                text = m.group(1) if m else ""
                actions.append(Action(type="send_telegram", params={"chat_id": chat, "text": text}))
            else:
                actions.append(Action(type="http_request", params={
                    "url": url, "method": el.findtext(".//Method", "GET")}))
        elif "ActionWriteFile" in cls:
            actions.append(Action(type="save_file", params={
                "path": el.findtext(".//Path", "out.txt"),
                "content_template": el.findtext(".//Content", ""),
            }))
        elif "ActionWifi" in cls:
            state = el.findtext(".//State", "Enable")
            actions.append(Action(type="toggle_wifi", params={
                "state": "on" if state == "Enable" else "off"}))
        elif "ActionVolume" in cls:
            actions.append(Action(type="set_volume", params={
                "level": int(el.findtext(".//Level", "50") or 50)}))
        elif "ActionWait" in cls:
            actions.append(Action(type="wait", params={
                "seconds": int(el.findtext(".//Seconds", "1") or 1)}))
        # TODO-comment element (komentar XML) diabaikan otomatis
    return actions


# ---------------------------------------------------------------- n8n

_N8N_TRIGGER = {
    "n8n-nodes-base.webhook": "webhook",
    "n8n-nodes-base.scheduleTrigger": "time",
    "n8n-nodes-base.emailReadImap": "email_received",
}

_N8N_ACTION = {
    "n8n-nodes-base.httpRequest": "http_request",
    "n8n-nodes-base.telegram": "send_telegram",
    "n8n-nodes-base.executeCommand": "run_command",
    "n8n-nodes-base.readWriteFile": "save_file",
    "n8n-nodes-base.wait": "wait",
    "n8n-nodes-base.noOp": None,  # placeholder TODO -> lewati
}


def from_n8n_json(data: dict) -> AutomationIR:
    nodes = data.get("nodes", [])
    if not nodes:
        raise IRError("workflow n8n tidak punya node")

    trigger = Trigger(type="manual")
    actions: list[Action] = []
    name = data.get("name", "imported-n8n")
    name = re.sub(r"[^a-zA-Z0-9_-]", "-", name)

    for node in nodes:
        ntype = node.get("type", "")
        params = node.get("parameters", {})
        if ntype in _N8N_TRIGGER:
            t = _N8N_TRIGGER[ntype]
            if t == "webhook":
                trigger = Trigger(type="webhook", params={"path": params.get("path", name)})
            elif t == "time":
                interval = (params.get("rule", {}).get("interval") or [{}])[0]
                mins = interval.get("minutesInterval", 15)
                trigger = Trigger(type="time", params={"every_minutes": int(mins)})
            elif t == "email_received":
                trigger = Trigger(type="email_received", params={})
        elif ntype in _N8N_ACTION:
            at = _N8N_ACTION[ntype]
            if at is None:
                continue
            if at == "http_request":
                actions.append(Action(type="http_request", params={
                    "url": params.get("url", ""), "method": params.get("method", "GET")}))
            elif at == "send_telegram":
                actions.append(Action(type="send_telegram", params={
                    "chat_id": params.get("chatId", ""), "text": params.get("text", "")}))
            elif at == "run_command":
                actions.append(Action(type="run_command", params={"command": params.get("command", "")}))
            elif at == "save_file":
                actions.append(Action(type="save_file", params={
                    "path": params.get("fileName", "out.txt"),
                    "content_template": params.get("data", "")}))
            elif at == "wait":
                actions.append(Action(type="wait", params={"seconds": int(params.get("amount", 1))}))

    if not actions:
        raise IRError("tidak ada action yang bisa diimpor dari workflow n8n")
    return AutomationIR(name=name, description=f"diimpor dari n8n ({name})",
                        trigger=trigger, actions=actions, meta={"source": "reverse-n8n"})


# ---------------------------------------------------------------- Node-RED

def from_nodered_json(data: dict) -> AutomationIR:
    flows = data.get("flows", data if isinstance(data, list) else [])
    trigger = Trigger(type="manual")
    actions: list[Action] = []
    for node in flows:
        ntype = node.get("type", "")
        if ntype == "inject":
            repeat = node.get("repeat", "")
            m = re.search(r"every (\d+) minutes?", repeat)
            if m:
                trigger = Trigger(type="time", params={"every_minutes": int(m.group(1))})
            else:
                trigger = Trigger(type="manual")
        elif ntype == "http in":
            trigger = Trigger(type="webhook", params={"path": node.get("url", "").lstrip("/")})
        elif ntype == "http request":
            actions.append(Action(type="http_request", params={
                "url": node.get("url", ""), "method": node.get("method", "GET")}))
        elif ntype == "exec":
            actions.append(Action(type="run_command", params={"command": node.get("command", "")}))
        elif ntype == "file":
            actions.append(Action(type="save_file", params={
                "path": node.get("filename", "out.txt")}))
        elif ntype == "function":
            func = node.get("func", "")
            if "sendMessage" in func:
                m_chat = re.search(r"chat_id=([^&'\"]*)", func)
                m_text = re.search(r"text=([^&'\"]*)", func)
                actions.append(Action(type="send_telegram", params={
                    "chat_id": m_chat.group(1) if m_chat else "",
                    "text": m_text.group(1) if m_text else ""}))
            # notify (log) diabaikan — hanya logging
        elif ntype == "delay":
            secs = node.get("timeout", "1")
            unit = node.get("timeoutUnits", "s")
            mult = {"s": 1, "m": 60, "h": 3600}.get(unit, 1)
            actions.append(Action(type="wait", params={"seconds": int(float(secs) * mult)}))
    if not actions:
        raise IRError("tidak ada action yang bisa diimpor dari flow Node-RED")
    name = "imported-nodered"
    return AutomationIR(name=name, description="diimpor dari Node-RED",
                        trigger=trigger, actions=actions, meta={"source": "reverse-nodered"})


# ---------------------------------------------------------------- round-trip

def semantic_key(ir: AutomationIR) -> dict:
    """Sidik jari semantik IR: trigger.type + params + urutan action.type."""
    return {
        "trigger": ir.trigger.type,
        "params": ir.trigger.params,
        "actions": [a.type for a in ir.actions],
    }


def roundtrip_equal(ir: AutomationIR, target: str) -> bool:
    """IR -> target -> IR, cek semantik sama. Hanya target yang punya reverse parser."""
    code = __import__("autobridge.targets", fromlist=["compile_to"]).compile_to(ir, target)
    if target == "macrodroid":
        back = from_macrodroid_xml(code)
    elif target == "n8n":
        back = from_n8n_json(json.loads(code))
    elif target == "nodered":
        back = from_nodered_json(json.loads(code))
    else:
        raise ValueError(f"round-trip belum didukung untuk target '{target}'")
    return semantic_key(ir) == semantic_key(back)


if __name__ == "__main__":
    from .reverse_cli import main
    raise SystemExit(main())
