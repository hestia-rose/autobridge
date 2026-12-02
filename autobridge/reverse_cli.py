"""CLI reverse: impor automation yang sudah ada -> IR -> kompilasi ulang.

Usage:
    python -m autobridge.reverse macromacro.xml                 # lihat IR-nya
    python -m autobridge.reverse flow.n8n.json --target all -o out/
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from . import targets
from .ir import IRError
from .reverse import import_automation


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="autobridge-reverse",
                                     description="Impor automation lama -> IR -> kompilasi ulang")
    parser.add_argument("file", help="file automation (MacroDroid XML / n8n JSON / Node-RED JSON)")
    parser.add_argument("--target", default="all", choices=["all", *targets.TARGETS.keys()])
    parser.add_argument("-o", "--outdir", default="out")
    parser.add_argument("--save-ir", default=None, help="simpan IR ke file JSON ini")
    args = parser.parse_args(argv)

    try:
        ir = import_automation(args.file)
    except (IRError, OSError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    print(f"[i] sumber : {args.file}")
    print(f"[i] trigger: {ir.trigger.type} {ir.trigger.params or ''}")
    print(f"[i] actions: {', '.join(a.type for a in ir.actions)}")

    chosen = list(targets.TARGETS) if args.target == "all" else [args.target]
    os.makedirs(args.outdir, exist_ok=True)

    if args.save_ir:
        with open(args.save_ir, "w", encoding="utf-8") as f:
            json.dump(ir.to_dict(), f, indent=2, ensure_ascii=False)
        print(f"[i] IR disimpan -> {args.save_ir}")
    for t in chosen:
        out_path = os.path.join(args.outdir, f"{ir.name}.{targets.EXTENSIONS[t]}")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(targets.compile_to(ir, t))
        print(f"[+] {t:12s} -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
