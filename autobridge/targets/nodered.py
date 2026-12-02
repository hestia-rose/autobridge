"""Compiler Node-RED (flows JSON).

Menghasilkan flows array Node-RED yang bisa diimpor langsung (format resmi:
tiap node punya `wires: [[id_berikutnya]]`):
- trigger time  -> inject node (repeat)
- trigger webhook -> http in node
- trigger lain  -> inject manual (dengan komentar)
- actions       -> http request / exec / file / function / delay nodes
"""

from __future__ import annotations

import json

from ..ir import AutomationIR


def compile(ir: AutomationIR) -> str:
    nodes: list[dict] = []

    trigger = _trigger_node(ir)
    nodes.append(trigger)
    prev_id = trigger["id"]

    for i, a in enumerate(ir.actions):
        node = _action_node(a, i)
        # sambungkan node sebelumnya -> node ini
        for n in nodes:
            if n["id"] == prev_id:
                n["wires"] = [[node["id"]]]
        nodes.append(node)
        prev_id = node["id"]

    return json.dumps({"flows": nodes}, indent=2, ensure_ascii=False)


def _nid(ir: AutomationIR, suffix: str) -> str:
    return f"autobridge-{ir.name}-{suffix}"


def _trigger_node(ir: AutomationIR) -> dict:
    t = ir.trigger
    if t.type == "time":
        every = t.params.get("every_minutes")
        if every:
            node = {"type": "inject", "repeat": f"every {int(every)} minutes", "props": []}
        else:
            node = {"type": "inject", "repeat": "", "once": False,
                    "note": f"cron '{t.params.get('cron', '')}' — atur di tab Repeat/Specific time"}
    elif t.type == "webhook":
        node = {"type": "http in", "url": "/" + t.params.get("path", ir.name), "method": "post"}
    else:
        node = {"type": "inject", "note": f"trigger '{t.type}' dikirim oleh bridge eksternal"}
    node.update({
        "id": _nid(ir, "trigger"), "z": "autobridge-flow", "name": f"trigger: {t.type}",
        "x": 100, "y": 100, "wires": [],
    })
    return node


def _action_node(a, i: int) -> dict:
    p = a.params
    nid = f"autobridge-act-{i}"
    pos = {"x": 320 + i * 200, "y": 100, "wires": []}
    if a.type == "http_request":
        return {"id": nid, "type": "http request", "name": a.type,
                "method": p.get("method", "GET").upper(), "url": p.get("url", ""),
                **pos}
    if a.type == "run_command":
        return {"id": nid, "type": "exec", "name": a.type, "command": p.get("command", ""),
                "addpay": False, **pos}
    if a.type == "save_file":
        return {"id": nid, "type": "file", "name": a.type, "filename": p.get("path", ""),
                "appendNewline": False, "overwriteFile": "false", **pos}
    if a.type == "send_telegram":
        code = (
            "msg.url = 'https://api.telegram.org/bot' + env.get('TELEGRAM_BOT_TOKEN') + '/sendMessage';\n"
            f"msg.payload = 'chat_id={p.get('chat_id', '')}&text={p.get('text', '')}';\n"
            "return msg;"
        )
        return {"id": nid, "type": "function", "name": "send telegram", "func": code, **pos}
    if a.type == "notify":
        code = (f"msg.payload = '{p.get('title', 'AutoBridge')}: {p.get('body', '')}';\n"
                "node.warn(msg.payload);\nreturn msg;")
        return {"id": nid, "type": "function", "name": "notify (log)", "func": code, **pos}
    if a.type == "wait":
        return {"id": nid, "type": "delay", "name": a.type,
                "pauseType": "delay", "timeout": str(int(p.get("seconds", 1))), "timeoutUnits": "seconds", **pos}
    return {"id": nid, "type": "comment", "name": f"TODO: {a.type} belum didukung", "info": "", **pos}
