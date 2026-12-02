"""CLI AutoBridge.

Usage:
    python -m autobridge.cli examples/sms-bank-otp.json --target all -o out/
    python -m autobridge.cli ir.json --target autohotkey
"""

from __future__ import annotations

import argparse
import os
import sys

from . import targets
from .ir import AutomationIR, IRError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="autobridge", description="Kompilasi IR automation ke target perangkat")
    parser.add_argument("ir_file", help="file JSON berisi Automation IR")
    parser.add_argument("--target", default="all", choices=["all", *targets.TARGETS.keys()],
                        help="target kompilasi (default: all)")
    parser.add_argument("-o", "--outdir", default="out", help="folder output (default: out/)")
    args = parser.parse_args(argv)

    try:
        ir = AutomationIR.from_json_file(args.ir_file)
    except (IRError, OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    chosen = list(targets.TARGETS) if args.target == "all" else [args.target]
    os.makedirs(args.outdir, exist_ok=True)

    for t in chosen:
        out_path = os.path.join(args.outdir, f"{ir.name}.{targets.EXTENSIONS[t]}")
        code = targets.compile_to(ir, t)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(code)
        print(f"[+] {t:12s} -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
