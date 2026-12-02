"""Parser offline: prompt bahasa manusia (Indonesia) -> Automation IR.

Tanpa LLM, tanpa jaringan — deterministik, cocok untuk pola umum.
Kalau prompt terlalu rumit, gunakan autobridge.llm.prompt_to_ir.
"""

from __future__ import annotations

import re

from .ir import Action, AutomationIR, IRError, Trigger
from .glossary import GLOSSARY

_NUM_WORDS = {"satu": 1, "dua": 2, "tiga": 3, "lima": 5, "sepuluh": 10,
              "lima belas": 15, "tiga puluh": 30, "enam puluh": 60}


def _num(text: str, default: int) -> int:
    m = re.search(r"(\d+)", text)
    if m:
        return int(m.group(1))
    for w, v in _NUM_WORDS.items():
        if w in text:
            return v
    return default


def _slug(text: str, fallback: str = "automation") -> str:
    words = re.findall(r"[a-zA-Z0-9]+", text.lower())[:4]
    return "-".join(words) if words else fallback


def parse_prompt(prompt: str) -> AutomationIR:
    """Ubah prompt bahasa Indonesia/Inggris sederhana menjadi IR."""
    p = prompt.strip()
    low = p.lower()

    trigger = _parse_trigger(low, p)
    actions = _parse_actions(low, p)
    if not actions:
        raise IRError(
            "tidak ada action yang bisa dikenali dari prompt. "
            "Sebut minimal satu aksi: kirim telegram / simpan ke file / "
            "http request / jalankan perintah / notifikasi / volume / tunggu"
        )

    name = _slug(p)
    return AutomationIR(
        name=name,
        description=p[:200],
        trigger=trigger,
        actions=actions,
        meta={"source": "offline-parser"},
    )


def _parse_trigger(low: str, orig: str) -> Trigger:
    # pola "tiap/setiap N menit"
    m = re.search(r"(?:tiap|setiap|every)\s+(\d+|satu|dua|tiga|lima|sepuluh|enam puluh)\s*(menit|jam)", low)
    if m:
        n = _num(m.group(1), 15)
        if m.group(2) == "jam":
            n = n * 60
        return Trigger(type="time", params={"every_minutes": n})

    # pola "jam 7" / "pukul 7 pagi"
    m = re.search(r"(?:jam|pukul|at)\s+(\d{1,2})(?::(\d{2}))?\s*(pagi|siang|sore|malam)?", low)
    if m and ("tiap" in low or "setiap" in low or "setiap hari" in low or "harian" in low or True):
        hour = int(m.group(1))
        minute = int(m.group(2) or 0)
        part = m.group(3)
        if part in ("sore",) and hour < 12:
            hour += 12
        elif part == "malam" and hour < 12:
            hour += 12 if hour < 6 else 0
        elif part == "pagi" and hour == 12:
            hour = 0
        return Trigger(type="time", params={"cron": f"{minute} {hour} * * *"})

    # SMS
    m = re.search(r"sms(?:\s+(?:dari|from)\s+([\w.-]+))?", low)
    if m and ("kalau" in low or "kalo" in low or "jika" in low or "saat" in low or "dari" in low or "masuk" in low):
        sender = m.group(1)
        params = {}
        if sender and sender not in ("ada", "dari"):
            params["sender_contains"] = sender.upper()
        return Trigger(type="sms_received", params=params)

    # email
    m = re.search(r"email(?:\s+dari\s+(\S+))?", low)
    if m:
        params = {}
        if m.group(1):
            params["from_contains"] = m.group(1)
        return Trigger(type="email_received", params=params)

    # notifikasi aplikasi
    m = re.search(r"(?:notif(?:ikasi)?|notifikasi)\s+(?:dari|dari aplikasi|app)\s+(\S+)", low)
    if m:
        return Trigger(type="notification", params={"app_package": m.group(1)})

    # wifi
    m = re.search(r"wifi(?:\s+(\S+))?", low)
    if m and ("tersambung" in low or "connect" in low or "nyambung" in low):
        params = {}
        if m.group(1) and m.group(1) not in ("nyambung", "tersambung", "connect"):
            params["ssid"] = m.group(1)
        return Trigger(type="wifi_connected", params=params)

    # default: manual
    return Trigger(type="manual", params={})


def _parse_actions(low: str, orig: str) -> list[Action]:
    actions: list[Action] = []

    # telegram
    if "telegram" in low or "kabari" in low or "kabarin" in low:
        chat = "$TELEGRAM_CHAT_ID"
        m = re.search(r"chat[_ ]?id\s+(\S+)", low)
        if m:
            chat = m.group(1)
        actions.append(Action(type="send_telegram", params={"chat_id": chat, "text": "{event_summary}"}))

    # simpan file
    m = re.search(r"(?:simpan|catat|save)\s+(?:ke|di|to)?\s*(?:file\s+)?([\w./-]+\.\w+)", low)
    if m:
        actions.append(Action(type="save_file", params={"path": m.group(1), "content_template": "{event_summary}"}))

    # http request
    m = re.search(r"https?://\S+", orig)
    if m:
        actions.append(Action(type="http_request", params={"url": m.group(0).rstrip(".,;"), "method": "GET"}))

    # run command
    m = re.search(r"(?:jalankan|run|eksekusi)\s+(?:perintah\s+)?[\"']?([^\"']+)[\"']?", low)
    if m and "telegram" not in m.group(1):
        actions.append(Action(type="run_command", params={"command": m.group(1).strip()}))

    # volume
    m = re.search(r"volume\s*(\d{1,3})?", low)
    if m or "senyap" in low or "bisu" in low:
        if "senyap" in low or "bisu" in low:
            actions.append(Action(type="set_volume", params={"level": 0}))
        else:
            level = _num(m.group(1), 50) if m and m.group(1) else 50
            actions.append(Action(type="set_volume", params={"level": level}))

    # tunggu
    m = re.search(r"tunggu\s+(\d+)\s*(detik|menit)", low)
    if m:
        secs = int(m.group(1)) * (60 if m.group(2) == "menit" else 1)
        actions.append(Action(type="wait", params={"seconds": secs}))

    # notify (kalau tidak ada aksi lain yang cocok dan ada kata notif)
    if not actions and ("notif" in low or "beri tahu" in low):
        actions.append(Action(type="notify", params={"title": "AutoBridge", "body": "{event_summary}"}))

    return actions


def glossary_text() -> str:
    """Glosarium sebagai teks untuk disuntikkan ke system prompt LLM."""
    lines = [f"- {k}: {v}" for k, v in GLOSSARY.items()]
    return "\n".join(lines)
