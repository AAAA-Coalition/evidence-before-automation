# -*- coding: utf-8 -*-
"""SessionStart / PreCompact: re-inject the session's pinned core rules (the "socle").

MISTAKE IT PREVENTS
  A rule the owner gave in the middle of a session is lost when the
  conversation is compacted: the memory index only carries a title, and the
  summary drops what was said along the way. Origin (anonymised): a
  non-negotiable figure given by the owner was contested by the session
  although five memory notes carried it.

WHAT IT DOES
  - SessionStart (startup, resume, compact): adds the file named by `socle`
    in the configuration to the context, cut at `socle_plafond` characters
    (default 8000; Claude Code caps hook context at about 10 000).
  - PreCompact: prints an instruction to copy the core rules verbatim into the
    summary. The documentation does not promise this reaches the summariser;
    the guarantee is the SessionStart "compact" re-injection that follows.
  - No configuration, no file, unreadable file: silence, exit 0.

    python -S socle.py --temoin
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True  # never leave __pycache__ in a shared repository
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commun  # noqa: E402


def texte_socle(c):
    p = commun.chemin_cfg(c, "socle")
    if not p:
        return ""
    try:
        with io.open(p, encoding="utf-8-sig", errors="replace") as f:
            t = f.read()
    except OSError:
        return ""
    plafond = int(c.get("socle_plafond") or 8000)
    if len(t) > plafond:
        t = t[:plafond] + "\n[... cut at %d characters]" % plafond
    return t.strip()


def main():
    c = commun.config()
    charge = commun.lire_charge()
    ev = charge.get("hook_event_name") or ""
    t = texte_socle(c)
    if not t:
        return 0
    if ev == "PreCompact":
        sys.stdout.write("When you write the summary, copy these core rules VERBATIM, unchanged:\n\n" + t + "\n")
        return 0
    if ev == "SessionStart":
        commun.contexte("SessionStart", "CORE RULES (pinned, re-read after every start and compaction):\n\n" + t)
    return 0


def temoin():
    d = tempfile.mkdtemp(prefix="harnais_socle_")
    regle = "RULE-ONE: the owner's figure is not negotiable."
    with io.open(os.path.join(d, "socle.md"), "w", encoding="utf-8") as f:
        f.write(regle)
    cfg_ok = os.path.join(d, "ok.json")
    cfg_vide = os.path.join(d, "vide.json")
    json.dump({"socle": "socle.md"}, io.open(cfg_ok, "w", encoding="utf-8"))
    json.dump({"socle": "absent.md"}, io.open(cfg_vide, "w", encoding="utf-8"))

    def run(cfg, ev):
        p = subprocess.run([sys.executable, "-S", __file__, "--config", cfg],
                           input=json.dumps({"hook_event_name": ev, "source": "compact"}).encode(),
                           capture_output=True, timeout=20)
        return p.returncode, p.stdout.decode("utf-8", "replace")

    r1 = run(cfg_ok, "SessionStart")
    r2 = run(cfg_ok, "PreCompact")
    r3 = run(cfg_vide, "SessionStart")
    r4 = run(cfg_ok, "UserPromptSubmit")
    return commun.temoin_rapport("socle", [
        ("speaks: SessionStart injects the core rules", r1[0] == 0 and regle in r1[1] and "additionalContext" in r1[1]),
        ("speaks: PreCompact asks to copy them verbatim", r2[0] == 0 and regle in r2[1]),
        ("silent: core file missing", r3 == (0, "")),
        ("silent: other event", r4 == (0, "")),
    ])


if __name__ == "__main__":
    if "--temoin" in sys.argv:
        sys.exit(temoin())
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001
        sys.exit(0)
