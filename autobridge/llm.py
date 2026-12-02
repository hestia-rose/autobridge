"""Prompt bahasa manusia -> Automation IR lewat LLM (OpenAI-compatible).

Pakai API apa pun yang kompatibel OpenAI (OpenAI, Groq, OpenRouter,
gateway lokal Ollama, dll). Tanpa API key, jatuh ke parser offline
(autobridge.offline_parser).

Retry: hasil LLM divalidasi dengan AutomationIR; kalau tidak valid,
pesan error dikirim balik ke LLM (maks 3 percobaan).
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
import urllib.error

from .ir import AutomationIR, IRError
from .offline_parser import glossary_text, parse_prompt

SYSTEM_PROMPT = """Kamu adalah kompiler bahasa manusia -> Automation IR AutoBridge.
Tugas: ubah deskripsi otomasi pengguna menjadi SATU objek JSON IR yang valid.
Balas HANYA objek JSON tanpa penjelasan, tanpa markdown, tanpa ```.

Skema IR:
{{
  "name": "kebab-case-unik (huruf kecil, angka, tanda minus)",
  "description": "ringkasan 1 kalimat",
  "trigger": {{"type": "...", "params": {{}}}},
  "actions": [{{"type": "...", "params": {{}}}}],
  "meta": {{"source": "llm"}}
}}

Trigger yang valid:
- sms_received        params: sender_contains (opsional)
- notification        params: app_package, title_contains
- time                params: cron ("m h * * *") ATAU every_minutes (angka)
- wifi_connected      params: ssid (opsional)
- email_received      params: from_contains, subject_contains
- webhook             params: path
- manual              params: {{}}

Action yang valid:
- notify          params: title, body
- send_telegram   params: chat_id ("$TELEGRAM_CHAT_ID" kalau tidak disebut), text
- http_request    params: url, method ("GET"/"POST"), headers (opsional), body (opsional)
- save_file       params: path, content_template
- run_command     params: command
- toggle_wifi     params: state ("on"/"off")
- set_volume      params: level (0-100)
- wait            params: seconds (angka)

Aturan:
1. Template variabel: {{sms_body}}, {{sms_sender}}, {{http_body}}, {{event_summary}}, {{now}}
2. Jangan mengarang trigger/action di luar daftar.
3. Pilih trigger PALING sederhana yang memenuhi maksud pengguna.
4. Glosarium istilah lokal:
{glossary}

Contoh:

Prompt: "kalau ada SMS dari BCA, simpan ke otp.txt terus kabarin aku di Telegram"
IR: {{"name": "sms-bca-otp", "description": "Simpan SMS BCA dan kabari Telegram", "trigger": {{"type": "sms_received", "params": {{"sender_contains": "BCA"}}}}, "actions": [{{"type": "save_file", "params": {{"path": "otp.txt", "content_template": "{{sms_body}}"}}}}, {{"type": "send_telegram", "params": {{"chat_id": "$TELEGRAM_CHAT_ID", "text": "SMS BCA: {{sms_body}}"}}}}], "meta": {{"source": "llm"}}}}

Prompt: "tiap 30 menit cek https://api.example.com/status"
IR: {{"name": "cek-status-30-menit", "description": "Cek status API tiap 30 menit", "trigger": {{"type": "time", "params": {{"every_minutes": 30}}}}, "actions": [{{"type": "http_request", "params": {{"url": "https://api.example.com/status", "method": "GET"}}}}], "meta": {{"source": "llm"}}}}
"""


class LLMError(RuntimeError):
    """LLM gagal menghasilkan IR valid."""


def prompt_to_ir(
    prompt: str,
    api_base: str | None = None,
    api_key: str | None = None,
    model: str | None = None,
    max_retries: int = 3,
) -> AutomationIR:
    """Prompt -> IR. Pakai LLM kalau ada kredensial, fallback parser offline."""
    api_base = api_base or os.environ.get("AUTOBRIDGE_API_BASE", "https://api.openai.com/v1")
    api_key = api_key or os.environ.get("AUTOBRIDGE_API_KEY", "")
    model = model or os.environ.get("AUTOBRIDGE_MODEL", "gpt-4o-mini")

    if not api_key:
        return parse_prompt(prompt)

    system = SYSTEM_PROMPT.format(glossary=glossary_text())
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": prompt},
    ]
    last_error: Exception | None = None

    for attempt in range(max_retries):
        raw = _chat(api_base, api_key, model, messages)
        data = _extract_json(raw)
        try:
            ir = AutomationIR.from_dict(data)
            ir.meta.setdefault("source", "llm")
            ir.meta["llm_model"] = model
            return ir
        except (IRError, KeyError, TypeError) as e:
            last_error = e
            # feedback ke LLM: perbaiki JSON-nya
            messages.append({"role": "assistant", "content": raw[:2000]})
            messages.append({
                "role": "user",
                "content": f"JSON kamu tidak valid: {e}. Perbaiki dan balas HANYA JSON yang valid.",
            })

    raise LLMError(f"LLM gagal menghasilkan IR valid setelah {max_retries} percobaan: {last_error}")


def _chat(api_base: str, api_key: str, model: str, messages: list[dict], timeout: int = 60) -> str:
    url = api_base.rstrip("/") + "/chat/completions"
    payload = json.dumps({
        "model": model,
        "messages": messages,
        "temperature": 0.2,
    }).encode()
    req = urllib.request.Request(url, data=payload, headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        raise LLMError(f"HTTP {e.code} dari {api_base}: {e.read().decode()[:300]}") from e
    except urllib.error.URLError as e:
        raise LLMError(f"gagal konek ke {api_base}: {e}") from e
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as e:
        raise LLMError(f"respons LLM tidak berbentuk chat completion: {data}") from e


def _extract_json(text: str) -> dict:
    """Ekstrak objek JSON pertama dari teks (toleran markdown fence)."""
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text)
    start = text.find("{")
    if start == -1:
        raise IRError("tidak ada '{' di respons LLM")
    # cari penutup yang seimbang
    depth = 0
    for i, ch in enumerate(text[start:], start):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[start:i + 1])
    raise IRError("JSON di respons LLM tidak tertutup")
