"""IR (Intermediate Representation) AutoBridge.

Format tengah yang jadi bahasa assembly-nya automation:
prompt bahasa manusia -> IR -> compiler target mana pun.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from typing import Any

# Trigger yang dikenal (v0.1)
TRIGGER_TYPES = {
    "sms_received",        # params: sender_contains (opsional)
    "notification",        # params: app_package, title_contains
    "time",                # params: cron ATAU every_minutes
    "wifi_connected",      # params: ssid
    "email_received",      # params: from_contains, subject_contains
    "webhook",             # params: path (untuk n8n/MCP)
    "manual",              # dijalankan manual
}

# Action yang dikenal (v0.1)
ACTION_TYPES = {
    "notify",          # params: title, body
    "send_telegram",   # params: chat_id, text (mendukung template {var})
    "http_request",    # params: url, method, headers, body
    "save_file",       # params: path, content_template
    "run_command",     # params: command (PC target)
    "toggle_wifi",     # params: state ("on"/"off")
    "set_volume",      # params: level (0-100)
    "wait",            # params: seconds
}


class IRError(ValueError):
    """IR tidak valid."""


@dataclass
class Trigger:
    type: str
    params: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        if self.type not in TRIGGER_TYPES:
            raise IRError(
                f"trigger.type '{self.type}' tidak dikenal. Pilihan: {sorted(TRIGGER_TYPES)}"
            )


@dataclass
class Action:
    type: str
    params: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        if self.type not in ACTION_TYPES:
            raise IRError(
                f"action.type '{self.type}' tidak dikenal. Pilihan: {sorted(ACTION_TYPES)}"
            )


@dataclass
class AutomationIR:
    name: str
    description: str
    trigger: Trigger
    actions: list[Action]
    conditions: list[dict[str, Any]] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        if not self.name or not self.name.replace("-", "").replace("_", "").isalnum():
            raise IRError("name wajib diisi dan hanya huruf/angka/-/_ (dipakai sebagai nama file)")
        self.trigger.validate()
        if not self.actions:
            raise IRError("minimal satu action")
        for a in self.actions:
            a.validate()

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AutomationIR":
        try:
            ir = cls(
                name=data["name"],
                description=data.get("description", ""),
                trigger=Trigger(
                    type=data["trigger"]["type"],
                    params=data["trigger"].get("params", {}),
                ),
                actions=[
                    Action(type=a["type"], params=a.get("params", {}))
                    for a in data.get("actions", [])
                ],
                conditions=data.get("conditions", []),
                meta=data.get("meta", {}),
            )
        except KeyError as e:
            raise IRError(f"field wajib hilang: {e}") from e
        ir.validate()
        return ir

    @classmethod
    def from_json_file(cls, path: str) -> "AutomationIR":
        with open(path, encoding="utf-8") as f:
            return cls.from_dict(json.load(f))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
