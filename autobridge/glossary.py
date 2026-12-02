"""Glosarium istilah lokal Indonesia untuk AutoBridge.

Dipakai dua arah:
1. Parser offline: kata kunci -> trigger/action IR
2. Prompt LLM: disuntikkan ke system prompt supaya istilah lokal
   (GoPay, pulsa, paket data, dll) langsung dipahami
"""

# istilah -> penjelasan singkat untuk LLM
GLOSSARY = {
    "GoPay": "e-wallet Gojek; notifikasi masuk lewat aplikasi 'id.gopay' atau SMS",
    "OVO": "e-wallet OVO; app 'ovo.id', notifikasi/transaksi",
    "DANA": "e-wallet DANA; app 'id.dana', notifikasi/transaksi",
    "Shopee": "e-commerce; app 'com.shoppo' (com.shopee.id), notifikasi pesanan",
    "Tokopedia": "e-commerce; app 'com.tokopedia', notifikasi pesanan",
    "Gojek": "app 'com.gojek.app', notifikasi pesanan/driver",
    "pulsa": "saldo telepon; cek via USSD (*888#, *123#, dst)",
    "paket data": "kuota internet; beli/cek via USSD atau app operator",
    "OTP": "kode verifikasi 4-8 digit dari SMS/email bank atau layanan",
    "m-banking": "aplikasi bank (BCA, BRI, Mandiri, dll); OTP biasanya lewat SMS",
    "Kurir": "notifikasi pengiriman paket (JNE, J&T, SiCepat, AnterAja)",
    "absen": "check-in kerja/sekolah; biasanya notifikasi aplikasi jam tertentu",
    "kabari aku": "aksi kirim notifikasi — default ke Telegram kalau disebut, kalau tidak pakai notify lokal",
    "berisik": "mode volume tinggi; set_volume 80-100",
    "senyap": "mode senyap; set_volume 0",
}

# kata kunci trigger untuk parser offline (huruf kecil semua)
TRIGGER_KEYWORDS = [
    (("sms",), "sms_received"),
    (("notif", "notifikasi"), "notification"),
    (("email",), "email_received"),
    (("wifi",), "wifi_connected"),
    (("tiap", "setiap", "setiap jam", "interval"), "time"),
    (("jam",), "time"),
    (("webhook", "http masuk", "request masuk"), "webhook"),
]

# kata kunci action untuk parser offline
ACTION_KEYWORDS = [
    (("telegram", "kabarin", "kabari"), "send_telegram"),
    (("simpan", "catat", "tulis ke file", "save"), "save_file"),
    (("http", "request", "ambil dari url", "fetch"), "http_request"),
    (("jalankan", "run", "eksekusi", "perintah"), "run_command"),
    (("wifi",), "toggle_wifi"),
    (("volume", "senyap", "bisu", "keras"), "set_volume"),
    (("tunggu", "delay"), "wait"),
    (("notif", "beri tahu", "pemberitahuan"), "notify"),
]
