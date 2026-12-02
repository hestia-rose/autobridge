# AutoBridge

**Satu prompt bahasa manusia → automation untuk semua perangkatmu.**

AutoBridge adalah *universal automation bridge*: kamu mendeskripsikan otomasi dalam bahasa biasa (Indonesia/Inggris), AutoBridge menerjemahkannya menjadi automation siap pakai untuk:

| Platform | Output |
|---|---|
| Android | MacroDroid / Tasker |
| Windows | AutoHotkey v2 |
| macOS | Hammerspoon (Lua) |
| Lintas platform | n8n workflow JSON |
| AI Agent | MCP server (`compile_automation` tool) |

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

**v0.1 — eksperimental.** Compiler menghasilkan kerangka yang berfungsi untuk kasus umum (pemicu SMS/notifikasi/waktu/jadwal, aksi notifikasi/HTTP/file/perintah). Format ekspor MacroDroid disederhanakan — uji dulu sebelum dipakai produksi.

## Mulai Cepat

```bash
pip install -e .
```

Kompilasi contoh IR ke semua target:

```bash
python -m autobridge.cli examples/sms-bank-otp.json --target all -o out/
```

Hasil:

```
out/sms-bank-otp.macrodroid.xml
out/sms-bank-otp.ahk
out/sms-bank-otp.lua
out/sms-bank-otp.n8n.json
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

Mengekspos tool `compile_automation(prompt, target)` — agen menulis prompt, AutoBridge mengompilasinya.

## Peta Jalan

Peta jalan lengkap per fase: [docs/roadmap.md](docs/roadmap.md)

Ringkasan:

- ✅ **Fase 0 — Fondasi**: skema IR, 4 compiler, CLI, MCP server, contoh
- 🔜 **Fase 1 — Prompt → IR**: prompt bahasa manusia langsung jadi automation (inti AI-nya)
- 📋 **Fase 2 — Perluasan compiler**: Tasker, Power Automate, Shortcuts, Node-RED, systemd
- 📋 **Fase 3 — Reverse compiler**: impor automation lama → IR
- 📋 **Fase 4 — Ekosistem**: katalog, CI, PyPI
- 💡 **Fase 5 — Lanjutan**: protokol jadul, sinkronisasi multi-perangkat, mode offline

## Lisensi

MIT
