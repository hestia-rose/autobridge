"""Compiler AutoHotkey v2 (Windows).

Menerjemahkan IR menjadi script AutoHotkey v2. Trigger Android-specific
(SMS, notifikasi aplikasi) tidak bisa dipetakan ke Windows murni —
di catat sebagai komentar TODO agar pengguna bisa menyambungkan via
bridge lain (mis. Tasker -> HTTP -> AHK).
"""

from __future__ import annotations

from ..ir import AutomationIR


def compile(ir: AutomationIR) -> str:
    lines: list[str] = []
    lines.append(f"; AutoBridge v0.1 — {ir.name}")
    lines.append(f"; {ir.description}")
    lines.append("; Target: AutoHotkey v2")
    lines.append("#Requires AutoHotkey v2.0")
    lines.append("")

    t = ir.trigger
    if t.type == "time":
        params = t.params
        if "every_minutes" in params:
            lines.append(f"SetTimer MainAction, {int(params['every_minutes']) * 60000}")
        elif "cron" in params:
            lines.append(f"; TODO: cron '{params['cron']}' — pakai SetTimer + cek A_Hour/A_Min")
        lines.append("MainAction() {")
    elif t.type == "webhook":
        port = t.params.get("port", 8765)
        path = t.params.get("path", ir.name)
        lines.append(f"; HTTP listener di 127.0.0.1:{port}/{path}")
        lines.append("HttpServer := listen()")
        lines.append("MainAction() {")
    elif t.type == "manual":
        lines.append(f"!^{ir.name.upper()}::MainAction()  ; hotkey Ctrl+Alt+Shift")
        lines.append("MainAction() {")
    else:
        lines.append(f"; TODO: trigger '{t.type}' butuh bridge eksternal di Windows.")
        lines.append(f"; Saran: Tasker/EventGhost kirim HTTP -> handler di bawah.")
        lines.append("MainAction() {")

    for a in ir.actions:
        lines.extend(_compile_action(a))
    lines.append("}")
    return "\n".join(lines) + "\n"


def _compile_action(a) -> list[str]:
    p = a.params
    if a.type == "notify":
        title = p.get("title", "AutoBridge").replace('"', "'")
        body = p.get("body", "").replace('"', "'")
        return [f'    TrayTip "{title}", "{body}"']
    if a.type == "http_request":
        url = p.get("url", "")
        method = p.get("method", "GET").upper()
        body = p.get("body", "")
        return [f'    ; HTTP {method} {url}',
                f'    req := ComObject("WinHttp.WinHttpRequest.5.1")',
                f'    req.Open("{method}", "{url}", false)',
                "    req.Send(" + ('"' + body.replace('"', "'") + '"' if body else "") + ")"]
    if a.type == "save_file":
        path = p.get("path", "out.txt")
        content = p.get("content_template", "").replace('"', "'")
        return [f'    FileAppend("{content}", "{path}")']
    if a.type == "run_command":
        cmd = p.get("command", "").replace('"', "'")
        return [f'    RunWait("{cmd}", , "Hide")']
    if a.type == "send_telegram":
        chat = p.get("chat_id", "$TELEGRAM_CHAT_ID")
        text = p.get("text", "").replace('"', "'")
        return [f'    ; kirim Telegram ke {chat}',
                '    tg := ComObject("WinHttp.WinHttpRequest.5.1")',
                '    tg.Open("POST", "https://api.telegram.org/bot" . EnvGet("TELEGRAM_BOT_TOKEN") . "/sendMessage", false)',
                '    tg.SetRequestHeader("Content-Type", "application/x-www-form-urlencoded")',
                f'    tg.Send("chat_id={chat}&text={text}")']
    if a.type == "wait":
        return [f"    Sleep {int(p.get('seconds', 1)) * 1000}"]
    if a.type == "toggle_wifi":
        state = "true" if p.get("state", "on") == "on" else "false"
        return [f"    ; toggle WiFi -> {state} (butuh netsh: `netsh interface set interface Wi-Fi {p.get('state', 'on')}`)",
                f'    RunWait(\'netsh interface set interface "Wi-Fi" {p.get("state", "on")}\', , "Hide")']
    if a.type == "set_volume":
        return [f"    ; TODO: set volume {p.get('level', 50)} — pakai VA.ahk / SoundSetVolume"]
        # jatuh ke default di bawah tak terjangkau karena return di atas
    return [f"    ; TODO: action '{a.type}' belum didukung compiler AutoHotkey"]
