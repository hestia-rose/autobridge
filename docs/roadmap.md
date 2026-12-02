# Peta Jalan AutoBridge

Status: **v0.1 — eksperimental**

## Fase 0 — Fondasi ✅ (selesai)

- [x] Skema IR + validasi (`autobridge/ir.py`)
- [x] Spesifikasi IR (`docs/ir-spec.md`)
- [x] Compiler AutoHotkey v2 (Windows)
- [x] Compiler Hammerspoon (macOS)
- [x] Compiler n8n (workflow JSON)
- [x] Compiler MacroDroid (eksperimental, perlu uji impor)
- [x] CLI (`python -m autobridge.cli`)
- [x] Kerangka MCP server (`mcp/server.py`)
- [x] Contoh IR siap kompilasi (`examples/`)

## Fase 1 — Prompt → IR (inti AI) ✅ (selesai, v0.2)

- [x] Modul `autobridge/llm.py`: prompt bahasa manusia → IR
  - [x] Parser berbasis LLM (OpenAI-compatible, bisa pakai provider mana pun — OpenAI, Groq, OpenRouter, Ollama)
  - [x] Validasi otomatis + retry kalau IR hasil LLM tidak valid (maks 3 percobaan, error dikirim balik ke LLM)
  - [x] Few-shot examples Indonesia → IR (disuntikkan ke system prompt)
  - [x] Ekstraksi JSON toleran (markdown fence, teks di sekitar JSON)
- [x] Parser offline deterministik (`autobridge/offline_parser.py`) — tanpa API key, tanpa internet, cocok pola umum
- [x] CLI: `autobridge "kalau ada SMS bank, kirim OTP ke Telegram"` langsung jadi file automation
- [x] MCP tool `create_from_prompt(prompt, target)` — agent cukup ngomong, AutoBridge yang mikir formatnya
- [x] Glosarium istilah lokal (`autobridge/glossary.py`): GoPay, OVO, DANA, Shopee, Tokopedia, Gojek, pulsa, paket data, OTP, m-banking, kurir, absen
- [x] Unit test (21 tes): IR, parser offline, 4 compiler, CLI

## Fase 2 — Perluasan compiler ✅ (selesai, v0.3)

- [x] Compiler Tasker (Android) — XML export (eksperimental)
- [x] Compiler Apple Shortcuts (macOS/iOS) — plist (eksperimental)
- [x] Compiler Node-RED (flows JSON, format `wires` resmi — bisa diimpor langsung)
- [x] Compiler systemd timer + bash installer (Linux server, siap `sudo bash`)
- [ ] Compiler Power Automate Desktop (Windows) — ditunda: format ekspor tertutup, tidak bisa dihasilkan andal dari luar
- [ ] Action/trigger tambahan: bluetooth, location, battery, media control, clipboard, call handling

## Fase 3 — Reverse compiler (impor) ✅ (selesai, v0.3)

- [x] Impor XML MacroDroid yang sudah ada → IR (`autobridge/reverse.py`)
- [x] Impor workflow n8n → IR
- [x] Impor flow Node-RED → IR
- [x] CLI: `python -m autobridge.reverse file --target all -o out/`
- [x] Round-trip test: IR → MacroDroid/n8n/Node-RED → IR identik semantik
- [ ] Impor task Tasker → IR (menunggu uji skema ekspor Tasker asli)

## Fase 4 — Ekosistem (sebagian, v0.3)

- [x] Katalog automation siap pakai (`gallery/`) — gojek-driver-notif, meeting-silent, server-healthcheck
- [x] CI: GitHub Actions — unittest (Python 3.10/3.11/3.12) + compile semua gallery & examples di setiap push
- [ ] CLI: `autobridge search <kata kunci>` untuk cari automation dari katalog
- [ ] Validasi lintas target: peringatan kalau suatu IR tidak realistis di target tertentu
- [ ] Dokumentasi multi-bahasa (ID + EN)
- [ ] Release PyPI: `pip install autobridge`

## Fase 5 — Lanjutan (ide)

- [ ] Bridge protokol jadul: SMS gateway, USSD, email IMAP polos
- [ ] Sinkronisasi antar perangkat: satu IR dijalankan di HP + PC + server sekaligus
- [ ] Mode offline: parser prompt → IR pakai model lokal (Ollama)
- [ ] Dashboard web sederhana: tulis prompt, lihat hasil, unduh file

## Konvensi versi

- Minor (0.x): tambah compiler/action tanpa ubah skema IR
- Skema IR berubah → minor version naik dan converter disediakan
