"""Compiler n8n (workflow JSON).

Menerjemahkan IR menjadi workflow n8n yang bisa diimpor langsung.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

from ..ir import AutomationIR


def compile(ir: AutomationIR) -> str:
    nodes: list[dict] = []
    connections: dict[str, list] = {}

    trigger = _trigger_node(ir)
    nodes.append(trigger["node"])
    prev = trigger["name"]

    for i, a in enumerate(ir.actions):
        node = _action_node(a, i)
        nodes.append(node["node"])
        connections.setdefault(prev, [])
        connections[prev].append([{"node": node["name"], "type": "main", "index": 0}])
        prev = node["name"]

    workflow = {
        "name": ir.name,
        "nodes": nodes,
        "connections": connections,
        "settings": {"executionOrder": "v1"},
        "meta": {"autobridge_version": "0.1.0", "generated_at": datetime.now(timezone.utc).isoformat()},
    }
    return json.dumps(workflow, indent=2, ensure_ascii=False)


def _trigger_node(ir: AutomationIR) -> dict:
    t = ir.trigger
    name = f"Trigger: {t.type}"
    if t.type == "webhook":
        return {"name": name, "node": {
            "parameters": {"path": t.params.get("path", ir.name), "httpMethod": "POST"},
            "name": name, "type": "n8n-nodes-base.webhook", "typeVersion": 2,
            "position": [0, 0], "webhookId": ir.name}}
    if t.type == "time":
        every = t.params.get("every_minutes")
        return {"name": name, "node": {
            "parameters": {"rule": {"interval": [{"field": "minutes", "minutesInterval": int(every or 15)}]}},
            "name": name, "type": "n8n-nodes-base.scheduleTrigger", "typeVersion": 1.2,
            "position": [0, 0]}}
    if t.type == "email_received":
        return {"name": name, "node": {
            "parameters": {"pollTimes": {"item": [{"mode": "everyMinute"}]},
                           "format": "simple", "postProcessAction": "read"},
            "name": name, "type": "n8n-nodes-base.emailReadImap", "typeVersion": 2,
            "position": [0, 0]}}
    # sms_received / notification / wifi_connected / manual -> butuh bridge eksternal
    return {"name": name, "node": {
        "parameters": {"httpMethod": "POST", "path": ir.name,
                       "note": f"trigger '{t.type}' dikirim oleh bridge eksternal (Tasker/EventGhost)"},
        "name": name, "type": "n8n-nodes-base.webhook", "typeVersion": 2,
        "position": [0, 0], "webhookId": ir.name}}


def _action_node(a, i: int) -> dict:
    name = f"{i + 1}. {a.type}"
    p = a.params
    if a.type == "http_request":
        return {"name": name, "node": {
            "parameters": {"method": p.get("method", "GET").upper(), "url": p.get("url", "")},
            "name": name, "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2,
            "position": [220 + i * 220, 0]}}
    if a.type == "send_telegram":
        return {"name": name, "node": {
            "parameters": {"chatId": p.get("chat_id", ""), "text": p.get("text", ""),
                           "additionalFields": {}},
            "name": name, "type": "n8n-nodes-base.telegram", "typeVersion": 1.2,
            "position": [220 + i * 220, 0], "credentials": {"telegramApi": {"id": "TELEGRAM", "name": "Telegram"}}}}
    if a.type == "run_command":
        return {"name": name, "node": {
            "parameters": {"command": p.get("command", "")},
            "name": name, "type": "n8n-nodes-base.executeCommand", "typeVersion": 1,
            "position": [220 + i * 220, 0]}}
    if a.type == "save_file":
        return {"name": name, "node": {
            "parameters": {"operation": "write", "fileName": p.get("path", "out.txt"),
                           "dataPropertyName": "data", "data": p.get("content_template", "")},
            "name": name, "type": "n8n-nodes-base.readWriteFile", "typeVersion": 1,
            "position": [220 + i * 220, 0]}}
    if a.type == "wait":
        return {"name": name, "node": {
            "parameters": {"amount": int(p.get("seconds", 1))},
            "name": name, "type": "n8n-nodes-base.wait", "typeVersion": 1.1,
            "position": [220 + i * 220, 0]}}
    return {"name": name, "node": {
        "parameters": {"note": f"action '{a.type}' belum didukung compiler n8n"},
        "name": name, "type": "n8n-nodes-base.noOp", "typeVersion": 1,
        "position": [220 + i * 220, 0]}}
