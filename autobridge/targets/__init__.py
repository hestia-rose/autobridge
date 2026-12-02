"""Dispatch compiler ke target."""

from __future__ import annotations

from . import autohotkey, hammerspoon, macrodroid, n8n

TARGETS = {
    "macrodroid": (macrodroid.compile, "xml"),
    "autohotkey": (autohotkey.compile, "ahk"),
    "hammerspoon": (hammerspoon.compile, "lua"),
    "n8n": (n8n.compile, "n8n.json"),
}

EXTENSIONS = {name: ext for name, (_, ext) in TARGETS.items()}


def compile_to(ir, target: str) -> str:
    if target not in TARGETS:
        raise ValueError(f"target '{target}' tidak dikenal. Pilihan: {sorted(TARGETS)}")
    fn, _ = TARGETS[target]
    return fn(ir)
