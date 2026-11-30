# -*- coding: utf-8 -*-
"""UserPromptSubmit: bring the three closest memory notes to each message.

MISTAKE IT PREVENTS
  A lesson already written in the vault is not used because nothing recalls
  it: the memory index loaded at start-up shows titles only, and the model
  rarely thinks of searching by itself. Origin (anonymised): with about 550
  notes, a benchmark of real situations found the useful note 48 % of the time
  with a manual search tool, 60 % with this automatic recall, and stayed
  silent on 5 neutral messages out of 5.

WHAT IT DOES
  Reads the message (`prompt`), scores the notes of the vault (`coffre` in the
  configuration: a folder of Markdown notes with an optional `name:` /
  `description:` header) by shared keywords, and adds at most 3 lines
  "note -- description". Private notes are never read (see commun.fiches).
  Silent on a short message, a slash command, or no note above the threshold.
  Keyword recall only: a semantic index can replace commun.rappeler later.

    python -S rappel_coffre.py --temoin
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


def main():
    c = commun.config()
    charge = commun.lire_charge()
    prompt = str(charge.get("prompt") or "")
    if len(prompt.strip()) < 15 or prompt.lstrip().startswith("/"):
        return 0
    notes = commun.rappeler(c, prompt, n=int(c.get("rappel_nombre") or 3))
    if not notes:
        return 0
    lignes = ["MEMORY RECALL -- notes of the vault close to this message; read the one that applies:"]
    lignes += ["- %s -- %s" % (nom, desc[:220]) for _, nom, desc in notes]
    commun.contexte("UserPromptSubmit", "\n".join(lignes))
    return 0


def temoin():
    d = tempfile.mkdtemp(prefix="harnais_rappel_")
    coffre = os.path.join(d, "vault")
    os.makedirs(coffre)
    notes = {
        "cmd-files-need-crlf.md": "---\nname: cmd-files-need-crlf\ndescription: a Windows .cmd scheduled task written with LF line endings and accents failed\n---\nWrite .cmd files in CRLF and ASCII.",
        "private-health.md": "---\nname: private-health\ndescription: windows scheduled task cmd file crlf private\n---\nprivate",
        "secret-note.md": "---\nname: secret-note\nprivate: true\ndescription: windows scheduled task cmd file crlf\n---\nx",
    }
    for nom, t in notes.items():
        io.open(os.path.join(coffre, nom), "w", encoding="utf-8").write(t)
    cfg = os.path.join(d, "h.json")
    json.dump({"coffre": "vault"}, io.open(cfg, "w", encoding="utf-8"))

    def run(prompt):
        p = subprocess.run([sys.executable, "-S", __file__, "--config", cfg],
                           input=json.dumps({"prompt": prompt}).encode(), capture_output=True, timeout=20)
        return p.returncode, p.stdout.decode("utf-8", "replace")

    r1 = run("please write a .cmd file for the windows scheduled task")
    r2 = run("hello, how was the meeting with the team yesterday?")
    r3 = run("/compact")
    return commun.temoin_rapport("rappel_coffre", [
        ("speaks: a .cmd task recalls the CRLF note", "cmd-files-need-crlf.md" in r1[1]),
        ("never: private notes (by name and by header)", "private-health" not in r1[1] and "secret-note" not in r1[1]),
        ("silent: neutral message", r2 == (0, "")),
        ("silent: slash command", r3 == (0, "")),
    ])


if __name__ == "__main__":
    if "--temoin" in sys.argv:
        sys.exit(temoin())
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001
        sys.exit(0)
