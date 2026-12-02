"""AutoBridge MCP server.

Mengekspos AutoBridge ke agent AI (Claude Desktop, dll) lewat MCP.
Tool: compile_automation(ir_json, target) -> hasil kompilasi.

Jalankan: python mcp/server.py
Dependensi: pip install mcp  (atau 'mcp[cli]')
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

# supaya bisa import autobridge dari root repo
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from autobridge.ir import AutomationIR, IRError  # noqa: E402
from autobridge import targets  # noqa: E402
from autobridge.llm import LLMError, prompt_to_ir  # noqa: E402

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    print("butuh paket 'mcp': pip install mcp", file=sys.stderr)
    raise SystemExit(1)

mcp = FastMCP("autobridge")


@mcp.tool()
def compile_automation(ir_json: str, target: str = "all") -> str:
    """Kompilasi Automation IR (JSON) menjadi automation siap pakai.

    Args:
        ir_json: string JSON sesuai docs/ir-spec.md
        target: macrodroid | autohotkey | hammerspoon | n8n | all
    Returns:
        Gabungan hasil kompilasi per target, dipisah header.
    """
    try:
        data = json.loads(ir_json)
        ir = AutomationIR.from_dict(data)
    except (json.JSONDecodeError, IRError) as e:
        return f"IR tidak valid: {e}"

    chosen = list(targets.TARGETS) if target == "all" else [target]
    parts = []
    for t in chosen:
        code = targets.compile_to(ir, t)
        parts.append(f"===== {t} ({ir.name}.{targets.EXTENSIONS[t]}) =====\n{code}")
    return "\n\n".join(parts)


@mcp.tool()
def create_from_prompt(prompt: str, target: str = "all") -> str:
    """Ubah prompt bahasa manusia menjadi automation siap pakai.

    Args:
        prompt: deskripsi otomasi bahasa Indonesia/Inggris, mis.
                "kalau ada SMS dari BCA kirim OTP ke Telegram"
        target: macrodroid | autohotkey | hammerspoon | n8n | all
    Returns:
        IR yang dihasilkan + hasil kompilasi per target.
    """
    try:
        ir = prompt_to_ir(prompt)
    except (LLMError, IRError) as e:
        return f"gagal parsing prompt: {e}"

    chosen = list(targets.TARGETS) if target == "all" else [target]
    parts = [f"IR: {json.dumps(ir.to_dict(), indent=2, ensure_ascii=False)}"]
    for t in chosen:
        code = targets.compile_to(ir, t)
        parts.append(f"===== {t} ({ir.name}.{targets.EXTENSIONS[t]}) =====\n{code}")
    return "\n\n".join(parts)


@mcp.tool()
def list_capabilities() -> str:
    """Daftar trigger/action IR dan target compiler yang tersedia."""
    return json.dumps({
        "triggers": sorted(__import__("autobridge.ir", fromlist=["TRIGGER_TYPES"]).TRIGGER_TYPES),
        "actions": sorted(__import__("autobridge.ir", fromlist=["ACTION_TYPES"]).ACTION_TYPES),
        "targets": sorted(targets.TARGETS),
    }, indent=2)


if __name__ == "__main__":
    mcp.run()
