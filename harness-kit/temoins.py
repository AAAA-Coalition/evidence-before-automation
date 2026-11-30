# -*- coding: utf-8 -*-
"""Run the witness (TEMOIN) of every hook of the harness kit.

A witness plants the real failure and checks that the hook SPEAKS, then plays a
neutral case and checks that it stays SILENT. A hook that speaks all the time
gets switched off within three days; a hook that never speaks protects nothing.

    python -S temoins.py [--config harnais.json]
Exit code 0 only when every witness is green.
"""
from __future__ import annotations

import os
import subprocess
import sys

KIT = os.path.dirname(os.path.abspath(__file__))
HOOKS = ["socle", "rappel_coffre", "lecons", "promesses", "boite", "avant_de_demander", "avant_de_conclure"]


def main():
    extra = []
    if "--config" in sys.argv:
        i = sys.argv.index("--config")
        extra = sys.argv[i:i + 2]
    rouges = []
    for h in HOOKS:
        print("== %s" % h)
        args = [sys.executable, "-S", os.path.join(KIT, "hooks", h + ".py"), "--temoin"]
        if h == "lecons":
            args += extra  # replays the cases of the manifest this session really uses
        try:
            code = subprocess.run(args, timeout=120).returncode
        except subprocess.TimeoutExpired:
            code = 124
        if code != 0:
            rouges.append(h)
    print("")
    print("ALL WITNESSES GREEN" if not rouges else "RED WITNESSES: " + ", ".join(rouges))
    return 0 if not rouges else 1


if __name__ == "__main__":
    sys.exit(main())
