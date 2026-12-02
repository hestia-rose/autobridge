"""CLI AutoBridge.

Usage:
    # dari file IR
    python -m autobridge.cli examples/sms-bank-otp.json --target all -o out/

    # langsung dari prompt bahasa manusia (LLM atau parser offline)
    python -m autobridge.cli "kalau ada SMS dari BCA kirim OTP ke Telegram"
    python -m autobridge.cli "tiap 30 menit cek https://api.example.com" --target n8n

Kredensial LLM (opsional; tanpa itu pakai parser offline):
    AUTOBRIDGE_API_BASE  (default https://api.openai.com/v1)
    AUTOBRIDGE_API_KEY
    AUTOBRIDGE_MODEL     (default gpt-4o-mini)
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from . import targets
from .ir import AutomationIR, IRError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="autobridge",
        description="Kompilasi prompt bahasa manusia / file IR menjadi automation per perangkat",
    )
    parser.add_argument("source", help="file JSON IR, ATAU prompt bahasa manusia langsung")
    parser.add_argument("--target", default="all", choices=["all", *targets.TARGETS.keys()],
                        help="target kompilasi (default: all)")
    parser.add_argument("-o", "--outdir", default="out", help="folder output (default: out/)")
    parser.add_argument("--api-base", default=None, help="base URL API OpenAI-compatible")
    parser.add_argument("--api-key", default=None, help="API key (lebih aman: env AUTOBRIDGE_API_KEY)")
    parser.add_argument("--model", default=None, help="nama model LLM")
    parser.add_argument("--save-ir", default=None, help="simpan IR hasil parsing ke file JSON ini")
    args = parser.parse_args(argv)

    # sumber IR: file atau prompt
    if os.path.isfile(args.source):
        try:
            ir = AutomationIR.from_json_file(args.source)
            src_label = args.source
        except (IRError, OSError, ValueError) as e:
            print(f"error: {e}", file=sys.stderr)
            return 1
    else:
        ir, src_label = _ir_from_prompt(args)

    # simpan IR kalau diminta
    if args.save_ir:
        with open(args.save_ir, "w", encoding="utf-8") as f:
            json.dump(ir.to_dict(), f, indent=2, ensure_ascii=False)
        print(f"[i] IR disimpan -> {args.save_ir}")

    chosen = list(targets.TARGETS) if args.target == "all" else [args.target]
    os.makedirs(args.outdir, exist_ok=True)

    print(f"[i] sumber : {src_label}")
    print(f"[i] trigger: {ir.trigger.type} {ir.trigger.params or ''}")
    print(f"[i] actions: {', '.join(a.type for a in ir.actions)}")

    for t in chosen:
        out_path = os.path.join(args.outdir, f"{ir.name}.{targets.EXTENSIONS[t]}")
        code = targets.compile_to(ir, t)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(code)
        print(f"[+] {t:12s} -> {out_path}")
    return 0


def _ir_from_prompt(args) -> tuple[AutomationIR, str]:
    from .llm import LLMError, prompt_to_ir

    prompt = args.source
    try:
        ir = prompt_to_ir(prompt, api_base=args.api_base, api_key=args.api_key, model=args.model)
        src = f"prompt: \"{prompt}\""
    except LLMError as e:
        print(f"warning: LLM gagal ({e}); coba parser offline...", file=sys.stderr)
        try:
            from .offline_parser import parse_prompt
            ir = parse_prompt(prompt)
            src = f"prompt (offline): \"{prompt}\""
        except IRError as e2:
            print(f"error: {e2}", file=sys.stderr)
            raise SystemExit(1)
    return ir, src


if __name__ == "__main__":
    raise SystemExit(main())
