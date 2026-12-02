"""Compiler Hammerspoon (macOS, Lua)."""

from __future__ import annotations

from ..ir import AutomationIR


def compile(ir: AutomationIR) -> str:
    lines: list[str] = []
    lines.append(f"-- AutoBridge v0.1 — {ir.name}")
    lines.append(f"-- {ir.description}")
    lines.append("-- Target: Hammerspoon (macOS)")
    lines.append("")

    t = ir.trigger
    if t.type == "time":
        every = t.params.get("every_minutes")
        if every:
            lines.append(f"local timer = hs.timer.doEvery({int(every) * 60}, mainAction)")
            lines.append("timer:start()")
        else:
            lines.append(f"-- TODO: cron '{t.params.get('cron', '')}' — pakai hs.timer.doEvery(60, cekJam)")
    elif t.type == "manual":
        lines.append(f"hs.hotkey.bind({{'ctrl', 'alt', 'cmd'}}, '{ir.name[:1].upper()}', mainAction)")
    elif t.type == "webhook":
        port = t.params.get("port", 8765)
        lines.append(f"-- TODO: hs.httpserver di port {port} -> panggil mainAction")
    else:
        lines.append(f"-- TODO: trigger '{t.type}' butuh bridge eksternal di macOS")

    lines.append("function mainAction()")
    for a in ir.actions:
        lines.extend(_compile_action(a))
    lines.append("end")
    return "\n".join(lines) + "\n"


def _compile_action(a) -> list[str]:
    p = a.params
    if a.type == "notify":
        title = p.get("title", "AutoBridge").replace('"', "'")
        body = p.get("body", "").replace('"', "'")
        return [f'    hs.alert.show("{title}: {body}")']
    if a.type == "http_request":
        url = p.get("url", "")
        method = p.get("method", "GET").upper()
        return [f'    hs.http.asyncGet("{url}", nil, function() end)  -- {method}']
    if a.type == "save_file":
        path = p.get("path", "out.txt")
        content = p.get("content_template", "").replace('"', "'")
        return [f'    local f = io.open("{path}", "a") f:write("{content}") f:close()']
    if a.type == "run_command":
        cmd = p.get("command", "").replace('"', "'")
        return [f'    hs.execute("{cmd}")']
    if a.type == "set_volume":
        return [f"    hs.audiodevice.defaultOutputDevice():setVolume({int(p.get('level', 50))})"]
    if a.type == "send_telegram":
        chat = p.get("chat_id", "$TELEGRAM_CHAT_ID")
        text = p.get("text", "").replace('"', "'")
        return [f'    -- kirim Telegram ke {chat}: {text}',
                '    local token = os.getenv("TELEGRAM_BOT_TOKEN")',
                f'    hs.http.asyncPost("https://api.telegram.org/bot" .. token .. "/sendMessage", "chat_id={chat}&text={text}", nil, function() end)']
    if a.type == "wait":
        return [f"    hs.timer.usleep({int(p.get('seconds', 1)) * 1000000})"]
    return [f"    -- TODO: action '{a.type}' belum didukung compiler Hammerspoon"]
