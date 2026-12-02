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

## Fase 2 — Perluasan compiler

- [ ] Compiler Tasker (Android) — `.tasker` / XML export
- [ ] Compiler Power Automate Desktop (Windows)
- [ ] Compiler Apple Shortcuts (macOS/iOS) — `.shortcut` file
- [ ] Compiler Node-RED (flows JSON)
- [ ] Compiler systemd timer + bash (Linux server)
- [ ] Action/trigger tambahan: bluetooth, location, battery, media control, clipboard, call handling

## Fase 3 — Reverse compiler (impor)

- [ ] Impor XML MacroDroid yang sudah ada → IR
- [ ] Impor task Tasker → IR
- [ ] Impor workflow n8n → IR
- [ ] Round-trip test: IR → target → IR harus identik semantik

## Fase 4 — Ekosistem

- [ ] Katalog automation siap pakai (`gallery/`) — koleksi IR teruji yang bisa diunduh
- [ ] CLI: `autobridge search <kata kunci>` untuk cari automation dari katalog
- [ ] Validasi lintas target: peringatan kalau suatu IR tidak realistis di target tertentu
- [ ] Dokumentasi multi-bahasa (ID + EN)
- [ ] CI: GitHub Actions test semua compiler di setiap push
- [ ] Release PyPI: `pip install autobridge`

## Fase 5 — Lanjutan (ide)

- [ ] Bridge protokol jadul: SMS gateway, USSD, email IMAP polos
- [ ] Sinkronisasi antar perangkat: satu IR dijalankan di HP + PC + server sekaligus
- [ ] Mode offline: parser prompt → IR pakai model lokal (Ollama)
- [ ] Dashboard web sederhana: tulis prompt, lihat hasil, unduh file

## Konvensi versi

- Minor (0.x): tambah compiler/action tanpa ubah skema IR
- Skema IR berubah → minor version naik dan converter disediakan
