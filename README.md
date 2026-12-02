# AutoBridge

**Satu prompt bahasa manusia → automation untuk semua perangkatmu.**

AutoBridge adalah *universal automation bridge*: kamu mendeskripsikan otomasi dalam bahasa biasa (Indonesia/Inggris), AutoBridge menerjemahkannya menjadi automation siap pakai untuk:

| Platform | Output |
|---|---|
| Android | MacroDroid / Tasker |
| Windows | AutoHotkey v2 |
| macOS | Hammerspoon (Lua) |
| macOS/iOS | Apple Shortcuts (plist) |
| Linux server | systemd timer + bash installer |
| Lintas platform | n8n + Node-RED workflow JSON |
| AI Agent | MCP server (`create_from_prompt`, `compile_automation`) |

Dan sebaliknya: automation lama (MacroDroid XML, n8n, Node-RED) bisa **diimpor balik jadi IR** lewat reverse compiler.

## Kenapa?

Orang membuat jembatan (bridge) AI ke platform tertentu secara terpisah-pisah. AutoBridge mengambil posisi berbeda: **satu format perantara (IR — Intermediate Representation)** yang menjadi "bahasa assembly-nya automation". Prompt → IR → kompilasi ke target mana pun.

```
"Kalau ada SMS dari bank, ambil kodenya, simpan, kabari aku di Telegram"
                              │
                              ▼  (LLM / manual)
                    ir/sms-bank-otp.json   ← format tengah
                              │
        ┌─────────────┬───────┴───────┬─────────────┐
        ▼             ▼               ▼             ▼
   MacroDroid    AutoHotkey      Hammerspoon      n8n
    (Android)     (Windows)        (macOS)      (self-host)
```

## Status

**v0.3 — 8 compiler + reverse compiler.** Prompt bahasa manusia (Indonesia/Inggris) langsung jadi automation: lewat LLM OpenAI-compatible, atau parser offline tanpa jaringan. Automation lama bisa diimpor balik ke IR (round-trip teruji). Format ekspor MacroDroid/Tasker/Shortcuts disederhanakan — uji dulu sebelum dipakai produksi.

## Mulai Cepat

```bash
pip install -e .
```

### Cara 1: langsung dari prompt bahasa manusia

```bash
# parser offline (tanpa API key, tanpa internet)
python -m autobridge.cli "kalau ada SMS dari BCA, simpan ke otp.txt terus kabarin aku di Telegram"

# lewat LLM (set env dulu)
export AUTOBRIDGE_API_BASE="https://api.openai.com/v1"
export AUTOBRIDGE_API_KEY="sk-..."
export AUTOBRIDGE_MODEL="gpt-4o-mini"
python -m autobridge.cli "tiap hari jam 7 pagi cek cuaca Jakarta, kirim ke Telegram"
```

Hasil:

```
out/sms-bank-otp.macrodroid.xml
out/sms-bank-otp.ahk
out/sms-bank-otp.lua
out/sms-bank-otp.n8n.json
```

### Cara 2: dari file IR

```bash
python -m autobridge.cli examples/sms-bank-otp.json --target all -o out/
```

### Cara 3: impor automation lama → IR → kompilasi ulang

```bash
python -m autobridge.reverse macro-lama.xml --target all -o out/
```

### Katalog siap pakai

Lihat `gallery/` — automation teruji yang tinggal dipakai:
`gojek-driver-notif`, `meeting-silent`, `server-healthcheck`.

### Jalankan tes

```bash
python -m unittest discover -s tests
```

## Format IR

```json
{
  "name": "sms-bank-otp",
  "description": "Ambil OTP dari SMS bank, simpan, kabari Telegram",
  "trigger": {
    "type": "sms_received",
    "params": { "sender_contains": "BCA" }
  },
  "actions": [
    { "type": "save_file", "params": { "path": "otp.txt", "content_template": "{sms_body}" } },
    { "type": "send_telegram", "params": { "chat_id": "$TELEGRAM_CHAT_ID", "text": "OTP: {otp_code}" } }
  ]
}
```

Spesifikasi lengkap: [docs/ir-spec.md](docs/ir-spec.md)

## MCP Server

Sambungkan AutoBridge ke agen AI mana pun (Claude Desktop, dll):

```bash
python mcp/server.py
```

Mengekspos 3 tool:
- `create_from_prompt(prompt, target)` — agent cukup ngomong bahasa manusia
- `compile_automation(ir_json, target)` — kompilasi IR eksplisit
- `list_capabilities()` — daftar trigger/action/target yang didukung

## Peta Jalan

Peta jalan lengkap per fase: [docs/roadmap.md](docs/roadmap.md)

Ringkasan:

- ✅ **Fase 0 — Fondasi**: skema IR, 4 compiler, CLI, MCP server, contoh
- 🔜 **Fase 1 — Prompt → IR** ✅ SELESAI: prompt bahasa manusia langsung jadi automation (LLM + parser offline + glosarium lokal + 21 unit test)
- 📋 **Fase 2 — Perluasan compiler** ✅ SELESAI (v0.3): Tasker, Shortcuts, Node-RED, systemd — total 8 target
- 📋 **Fase 3 — Reverse compiler** ✅ SELESAI (v0.3): impor MacroDroid/n8n/Node-RED → IR, round-trip teruji
- 📋 **Fase 4 — Ekosistem** (sebagian ✅): gallery + CI jalan; search & PyPI menyusul
- 💡 **Fase 5 — Lanjutan**: protokol jadul, sinkronisasi multi-perangkat, mode offline

## Lisensi

MIT
