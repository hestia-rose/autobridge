"""Compiler systemd (Linux server).

Menghasilkan SATU bash installer yang menulis `name.service` + `name.timer`
ke /etc/systemd/system/, lalu enable timer-nya. Trigger time dipetakan ke
OnCalendar (cron) atau OnUnitActiveSec (interval). Trigger lain -> manual
(systemd-run / start manual).
"""

from __future__ import annotations

from ..ir import AutomationIR


def compile(ir: AutomationIR) -> str:
    t = ir.trigger
    timer_cfg = ""
    manual_note = ""
    if t.type == "time":
        cron = t.params.get("cron")
        if cron:
            timer_cfg = f"OnCalendar={_cron_to_oncalendar(cron)}"
        else:
            mins = int(t.params.get("every_minutes", 15))
            timer_cfg = f"OnUnitActiveSec={mins * 60}s\nOnBootSec={mins * 60}s"
    else:
        manual_note = f"# trigger '{t.type}' bukan jadwal — jalankan manual: systemctl start {ir.name}.service"

    script = _action_script(ir.actions)

    return f"""#!/usr/bin/env bash
# AutoBridge v0.1 — {ir.name}
# {ir.description}
# Installer systemd: sudo bash {ir.name}.systemd.sh
set -euo pipefail

SERVICE=/etc/systemd/system/{ir.name}.service
TIMER=/etc/systemd/system/{ir.name}.timer
SCRIPT=/usr/local/bin/{ir.name}.sh

# 1) script aksi
cat > "$SCRIPT" <<'EOF'
{script}
EOF
chmod +x "$SCRIPT"

# 2) service unit
cat > "$SERVICE" <<EOF
[Unit]
Description=AutoBridge: {ir.description}

[Service]
Type=oneshot
ExecStart={script}
EOF

# 3) timer unit
cat > "$TIMER" <<EOF
[Unit]
Description=AutoBridge timer: {ir.name}

[Timer]
{timer_cfg}
Persistent=true

[Install]
WantedBy=timers.target
EOF

# 4) aktifkan
systemctl daemon-reload
{f"# {manual_note}" if manual_note else f"systemctl enable --now {ir.name}.timer"}
echo "AutoBridge '{ir.name}' terpasang."
"""


def _cron_to_oncalendar(cron: str) -> str:
    """Konversi cron sederhana 'm h * * *' ke OnCalendar systemd."""
    parts = cron.split()
    if len(parts) != 5:
        return f"*-*-* *:*:0  # TODO: cron kompleks '{cron}' — konversi manual"
    minute, hour = parts[0], parts[1]
    try:
        minute = f"{int(minute):02d}"
        hour = f"{int(hour):02d}"
    except ValueError:
        pass  # wildcard * dibiarkan apa adanya
    return f"*-*-* {hour}:{minute}:00"


def _action_script(actions) -> str:
    lines = ["#!/usr/bin/env bash", "# dibuat oleh AutoBridge", "set -uo pipefail", ""]
    for a in actions:
        p = a.params
        if a.type == "http_request":
            method = p.get("method", "GET").upper()
            if method == "GET":
                lines.append(f"curl -sS '{p.get('url', '')}'")
            else:
                lines.append(f"curl -sS -X {method} '{p.get('url', '')}'")
        elif a.type == "run_command":
            lines.append(p.get("command", ""))
        elif a.type == "save_file":
            lines.append(f"printf '%s\\n' '{p.get('content_template', '')}' >> '{p.get('path', 'out.txt')}'")
        elif a.type == "send_telegram":
            lines.append(
                f"curl -sS -X POST \"https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/sendMessage\" "
                f"-d 'chat_id={p.get('chat_id', '')}' -d 'text={p.get('text', '')}'"
            )
        elif a.type == "notify":
            lines.append(f"echo '{p.get('title', 'AutoBridge')}: {p.get('body', '')}'")
        elif a.type == "wait":
            lines.append(f"sleep {int(p.get('seconds', 1))}")
        else:
            lines.append(f"# TODO: action '{a.type}' belum didukung compiler systemd")
    return "\n".join(lines) + "\n"
