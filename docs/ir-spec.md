# Spesifikasi AutoBridge IR v0.1

IR (Intermediate Representation) adalah format JSON tengah antara
prompt bahasa manusia dan compiler target. Satu IR → banyak target.

## Struktur

```json
{
  "name": "string (wajib, huruf/angka/-/_)",
  "description": "string",
  "trigger": { "type": "...", "params": {} },
  "conditions": [],
  "actions": [ { "type": "...", "params": {} } ],
  "meta": {}
}
```

## Trigger

| type | params | Keterangan |
|---|---|---|
| `sms_received` | `sender_contains` | SMS masuk (Android) |
| `notification` | `app_package`, `title_contains` | Notifikasi aplikasi (Android) |
| `time` | `cron` atau `every_minutes` | Jadwal |
| `wifi_connected` | `ssid` | Tersambung WiFi |
| `email_received` | `from_contains`, `subject_contains` | Email masuk (IMAP) |
| `webhook` | `path`, `port` | HTTP masuk (n8n/MCP) |
| `manual` | — | Dijalankan manual/hotkey |

## Actions

| type | params | Keterangan |
|---|---|---|
| `notify` | `title`, `body` | Notifikasi lokal |
| `send_telegram` | `chat_id`, `text` | Kirim pesan Telegram |
| `http_request` | `url`, `method`, `headers`, `body` | HTTP keluar |
| `save_file` | `path`, `content_template` | Simpan file |
| `run_command` | `command` | Eksekusi perintah (PC) |
| `toggle_wifi` | `state` | `on` / `off` |
| `set_volume` | `level` | 0–100 |
| `wait` | `seconds` | Jeda |

## Template variabel

`content_template` dan `text` mendukung placeholder yang diisi runtime:

- `{sms_body}` — isi SMS pemicu
- `{sms_sender}` — pengirim
- `{http_body}` — body respons HTTP terakhir
- `{now}` — waktu saat eksekusi

## Aturan kompilasi

1. Compiler **wajib** memetakan trigger/action yang didukung target.
2. Yang tidak didukung → komentar `TODO` di output, **bukan error** —
   agar satu IR tetap bisa dikompilasi sebagian ke target mana pun.
3. Nama file output: `{name}.{ext}` dengan ekstensi per target
   (`.xml`, `.ahk`, `.lua`, `.n8n.json`).
