"""Dispatch compiler ke target."""

from __future__ import annotations

from . import autohotkey, hammerspoon, macrodroid, n8n, nodered, shortcuts, systemd, tasker

TARGETS = {
    "macrodroid": (macrodroid.compile, "xml"),
    "tasker": (tasker.compile, "tasker.xml"),
    "autohotkey": (autohotkey.compile, "ahk"),
    "hammerspoon": (hammerspoon.compile, "lua"),
    "n8n": (n8n.compile, "n8n.json"),
    "nodered": (nodered.compile, "nodered.json"),
    "systemd": (systemd.compile, "systemd.sh"),
    "shortcuts": (shortcuts.compile, "shortcut.plist"),
}

EXTENSIONS = {name: ext for name, (_, ext) in TARGETS.items()}

# platform tempat tiap target berjalan
PLATFORM = {
    "macrodroid": "android",
    "tasker": "android",
    "autohotkey": "windows",
    "hammerspoon": "macos",
    "shortcuts": "macos-ios",
    "n8n": "server",
    "nodered": "server",
    "systemd": "linux",
}


def compile_to(ir, target: str) -> str:
    if target not in TARGETS:
        raise ValueError(f"target '{target}' tidak dikenal. Pilihan: {sorted(TARGETS)}")
    fn, _ = TARGETS[target]
    return fn(ir)
