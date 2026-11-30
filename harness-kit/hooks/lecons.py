# -*- coding: utf-8 -*-
"""PreToolUse: ONE hook that reads a manifest of lessons, instead of one hook per lesson.

MISTAKE IT PREVENTS
  A lesson that stays text to re-read is not applied at the moment of the
  gesture. Origin (anonymised): of 29 lessons in a register, eight had stayed
  text, because mechanising one meant writing a new Python hook. Here adding a
  lesson is ONE entry of data in a JSON manifest. Rule kept from public prior
  art (joeblackwaslike/lessons-learned, learnwithparam/claude-verification-
  harness): promote a rule to a trigger only AFTER the same mistake repeated.

MANIFEST (`manifeste` in the configuration; default: lecons_depart.json of the kit)
  {"lecons": [{
     "id": "L-YYYYMMDD-SHORT-NAME",
     "outils": "Bash|PowerShell",        regex on the tool name
     "declencheur": "...",                regex on the tool's key argument
     "sauf_si": "...",                    optional regex that disarms it
     "bloquant": true,                    true = refuse the call ONCE (exit 2)
     "probleme": "...", "correctif": "...", "cout": "what it cost, dated",
     "cas": [["an argument", true], ["another", false]]   witness cases
  }]}
  Key argument: the command (Bash, PowerShell), the path plus the content
  (Write, Edit), the pattern (Grep), the path (Read), the prompt (CronCreate).

WHAT IT DOES
  Keeps the lessons whose tool and trigger match and whose `sauf_si` does not,
  shows at most two (blocking ones first). A blocking lesson refuses the call
  once for that exact argument in the session: re-issuing the same call passes
  (the session has read the lesson and decided). Optional: when `rappel_geste`
  is true, it also recalls one vault note close to the gesture (not twice in
  30 minutes for the same note).

    python -S lecons.py --temoin     (replays every `cas` of the manifest)
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True  # never leave __pycache__ in a shared repository
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commun  # noqa: E402

PLAFOND = 1800  # characters of context added per gesture


def manifeste(c):
    p = commun.chemin_cfg(c, "manifeste", os.path.join(commun.KIT, "lecons_depart.json"))
    try:
        with io.open(p, encoding="utf-8-sig") as f:
            d = json.load(f)
    except (OSError, ValueError, TypeError):
        return []
    return d.get("lecons", []) if isinstance(d, dict) else d


def argument(outil, entree):
    entree = entree or {}
    if outil in ("Bash", "PowerShell"):
        return str(entree.get("command") or "")
    if outil in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        return "%s\n%s" % (entree.get("file_path") or "", entree.get("content") or entree.get("new_string") or "")
    if outil == "Grep":
        return str(entree.get("pattern") or "")
    if outil == "Read":
        return str(entree.get("file_path") or "")
    return json.dumps(entree, ensure_ascii=False)[:4000]


def correspond(lecon, outil, arg):
    try:
        if not re.search("^(%s)$" % lecon.get("outils", ".*"), outil):
            return False
        if not re.search(lecon.get("declencheur") or "(?!)", arg, re.I | re.M):
            return False
        if lecon.get("sauf_si") and re.search(lecon["sauf_si"], arg, re.I | re.M):
            return False
        return True
    except re.error:
        return False


def texte(lecon):
    return "LESSON %s%s\n  Problem: %s\n  Do instead: %s\n  Cost: %s" % (
        lecon.get("id"), " (BLOCKING)" if lecon.get("bloquant") else "",
        lecon.get("probleme", ""), lecon.get("correctif", ""), lecon.get("cout", ""))


def main():
    c = commun.config()
    charge = commun.lire_charge()
    outil = str(charge.get("tool_name") or "")
    arg = argument(outil, charge.get("tool_input"))
    if not arg.strip():
        return 0
    touchees = [l for l in manifeste(c) if correspond(l, outil, arg)]
    touchees.sort(key=lambda l: (not l.get("bloquant"), l.get("priorite", 9)))
    touchees = touchees[:2]
    sid = charge.get("session_id") or ""

    bloquantes = [l for l in touchees if l.get("bloquant")]
    if bloquantes:
        e = commun.etat("lecons_bloquees", sid)
        vus = commun.lire_etat(e, [])
        cle = hashlib.sha1(("%s|%s" % (bloquantes[0].get("id"), arg)).encode("utf-8")).hexdigest()[:16]
        if cle not in vus:
            commun.ecrire_etat(e, (vus + [cle])[-200:])
            return commun.bloquer("CALL REFUSED ONCE by a lesson already paid for.\n" + "\n\n".join(texte(l) for l in touchees)
                                  + "\n\nIf the call is right anyway, issue it again unchanged: it will pass.")

    blocs = [texte(l) for l in touchees]
    if c.get("rappel_geste") and not touchees and len(arg) > 12:
        e = commun.etat("lecons_rappel", sid)
        vus = commun.lire_etat(e, {})
        maintenant = time.time()
        for _, nom, desc in commun.rappeler(c, outil + " " + arg[:400], n=1, seuil=4):
            if maintenant - vus.get(nom, 0) > 1800:
                vus[nom] = maintenant
                commun.ecrire_etat(e, vus)
                blocs.append("MEMORY RECALL before this gesture: %s -- %s" % (nom, desc[:200]))
    if blocs:
        commun.contexte("PreToolUse", "\n\n".join(blocs)[:PLAFOND])
    return 0


def temoin():
    resultats = []
    c = commun.config()
    L = manifeste(c)
    resultats.append(("the manifest loads (%d lessons)" % len(L), len(L) > 0))
    for l in L:
        outil = l.get("outils", "Bash").split("|")[0]
        for arg, attendu in l.get("cas", []):
            resultats.append(("%s %s on %r" % (l.get("id"), "speaks" if attendu else "silent", arg[:50]),
                              correspond(l, outil, arg) == attendu))
        if not any(a for _, a in l.get("cas", [])) or all(a for _, a in l.get("cas", [])):
            resultats.append(("%s has at least one speaking and one silent case" % l.get("id"), False))
    # blocking flow: refused once, then passes, through the real hook process
    d = tempfile.mkdtemp(prefix="harnais_lecons_")
    env = dict(os.environ, HARNAIS_ETAT=d)
    cmd = "git push --force origin main"
    def run():
        p = subprocess.run([sys.executable, "-S", __file__] + (sys.argv[sys.argv.index("--config"):sys.argv.index("--config") + 2] if "--config" in sys.argv else []),
                           input=json.dumps({"session_id": "t", "tool_name": "Bash", "tool_input": {"command": cmd}}).encode(),
                           capture_output=True, timeout=20, env=env)
        return p.returncode
    if any(correspond(l, "Bash", cmd) and l.get("bloquant") for l in L):
        r1, r2 = run(), run()
        resultats.append(("blocking lesson: first call refused (2), same call again passes (0)", (r1, r2) == (2, 0)))
    return commun.temoin_rapport("lecons", resultats)


if __name__ == "__main__":
    if "--temoin" in sys.argv:
        sys.exit(temoin())
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001
        sys.exit(0)
