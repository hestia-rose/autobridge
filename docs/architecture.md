# Arsitektur AutoBridge

```
┌─────────────────────────────────────────────────────────┐
│  Sumber IR                                              │
│  1. Tulis manual (examples/*.json)                      │
│  2. LLM: prompt bahasa manusia -> IR   (roadmap)        │
│  3. MCP server: agent AI memanggil compile_automation   │
└───────────────────────┬─────────────────────────────────┘
                        ▼
              ┌───────────────────┐
              │   Automation IR   │  docs/ir-spec.md
              │  (JSON tengah)    │  autobridge/ir.py
              └─────────┬─────────┘
                        ▼
              ┌───────────────────┐
              │      Compiler     │  autobridge/targets/
              │ dispatch by target│  autobridge/targets/__init__.py
              └──┬─────┬─────┬────┴──────┬───────────┘
                 ▼     ▼     ▼           ▼
           MacroDroid AutoHK Hammerspoon n8n
            (Android) (Win)   (macOS)   (self-host)
```

## Prinsip

1. **IR adalah kontrak.** Compiler boleh tertinggal fitur, IR tidak.
   Action/trigger baru ditambahkan ke IR dulu, compiler menyusul.
2. **Degradasi, bukan kegagalan.** Target yang belum mendukung suatu
   elemen menghasilkan `TODO` di output — bukan error — sehingga satu
   IR selalu menghasilkan sesuatu di semua target.
3. **Tidak ada runtime terpusat.** AutoBridge hanya menghasilkan file;
   eksekusi tetap di perangkat masing-masing (MacroDroid menjalankan
   XML-nya, n8n menjalankan workflow-nya, dst). Privasi tetap di tangan
   pengguna.

## Komponen

- `autobridge/ir.py` — model + validasi IR
- `autobridge/targets/` — compiler per platform
- `autobridge/cli.py` — CLI `python -m autobridge.cli`
- `mcp/server.py` — MCP server untuk agent AI
- `examples/` — IR siap kompilasi

## Rencana arah (v0.2+)

- **Parser prompt→IR**: modul `autobridge/llm.py` yang menerima prompt
  + deskripsi skema IR, memanggil LLM apa pun (OpenAI-compatible),
  memvalidasi hasilnya dengan `AutomationIR.from_dict`.
- **Reverse compiler**: impor XML MacroDroid yang sudah ada → IR,
  supaya automation lama bisa dimigrasi.
