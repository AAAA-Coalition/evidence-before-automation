# -*- coding: utf-8 -*-
"""PreToolUse on AskUserQuestion: has the owner already decided this somewhere else?

MISTAKE IT PREVENTS
  Asking the human owner a question they already answered to another session.
  Origin (anonymised): a session asked the owner to validate a collective
  e-mail; the owner had validated it the day before with a sibling session
  ("I already validated that! I told the other session!"). A memory note
  about it existed; it did not hold, because nothing recalled it at the moment
  of asking.

WHAT IT DOES
  Before an AskUserQuestion it looks for the significant words of the question in:
    - the decision registers listed in `decisions` (any text, Markdown or JSON file);
    - the messages of the last 72 hours sent by the identities in `decideurs`
      (the sessions that carry the owner's decisions), in any inbox under `boites`.
  A line (or message) that shares at least 3 significant words, and at least
  half of the question's words, is a match. On a match it refuses the question
  ONCE (exit 2) and quotes what it found. Asking the SAME question again passes:
  the check took place. No match: silence.

    python -S avant_de_demander.py --temoin
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True  # never leave __pycache__ in a shared repository
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commun  # noqa: E402


def question(entree):
    morceaux = []
    for q in (entree or {}).get("questions") or []:
        if isinstance(q, dict):
            morceaux.append(str(q.get("question") or ""))
            morceaux += [str(o.get("label") or "") for o in q.get("options") or [] if isinstance(o, dict)]
    if not morceaux:
        morceaux.append(str((entree or {}).get("question") or ""))
    return " ".join(morceaux)


def cherche(c, q):
    Q = commun.mots(q)
    if len(Q) < 3:
        return []
    seuil = max(3, (len(Q) + 1) // 2)
    trouves = []
    for cle in c.get("decisions") or []:
        p = commun.chemin_cfg({"x": cle, "_dossier": c.get("_dossier")}, "x")
        try:
            with io.open(p, encoding="utf-8-sig", errors="replace") as f:
                for ligne in f:
                    if len(Q & commun.mots(ligne)) >= seuil:
                        trouves.append("%s: %s" % (os.path.basename(p), ligne.strip()[:200]))
        except (OSError, TypeError):
            continue
    decideurs = set(c.get("decideurs") or [])
    if decideurs:
        for p in commun.messages_recents(commun.chemin_cfg(c, "boites"), 72):
            meta, corps = commun.entete(p, 20000)
            if meta.get("sender_conversation_id") in decideurs and len(Q & commun.mots(corps + " " + meta.get("subject", ""))) >= seuil:
                trouves.append("%s (%s): %s" % (meta.get("sender_conversation_id"), meta.get("timestamp_utc", ""), (meta.get("subject") or os.path.basename(p))[:160]))
    return trouves[:5]


def main():
    c = commun.config()
    charge = commun.lire_charge()
    if charge.get("tool_name") != "AskUserQuestion":
        return 0
    q = question(charge.get("tool_input"))
    T = cherche(c, q)
    if not T:
        return 0
    e = commun.etat("demander", charge.get("session_id") or "")
    vus = commun.lire_etat(e, [])
    cle = hashlib.sha1(commun.normaliser(q).encode("utf-8")).hexdigest()[:16]
    if cle in vus:
        return 0
    commun.ecrire_etat(e, (vus + [cle])[-200:])
    return commun.bloquer("QUESTION HELD ONCE: the owner may already have decided this.\n"
                          + "\n".join("  - " + t for t in T)
                          + "\nRead these first. If they do not answer the question, ask it again unchanged: it will pass.")


def temoin():
    d = tempfile.mkdtemp(prefix="harnais_demander_")
    io.open(os.path.join(d, "decisions.md"), "w", encoding="utf-8").write(
        "- 24/11: collective partner search e-mail validated, send it to all members on Monday\n- 20/11: budget cap 10 USD per month\n")
    cfg = os.path.join(d, "h.json")
    json.dump({"decisions": ["decisions.md"]}, io.open(cfg, "w", encoding="utf-8"))
    env = dict(os.environ, HARNAIS_ETAT=d)

    def run(texte):
        p = subprocess.run([sys.executable, "-S", __file__, "--config", cfg], capture_output=True, timeout=20, env=env,
                           input=json.dumps({"session_id": "t", "tool_name": "AskUserQuestion",
                                             "tool_input": {"questions": [{"question": texte, "options": []}]}}).encode())
        return p.returncode, p.stderr.decode("utf-8", "replace")

    q = "Do you validate the collective partner search e-mail to all members?"
    r1, r2 = run(q), run(q)
    r3 = run("Which colour do you prefer for the new website banner?")
    return commun.temoin_rapport("avant_de_demander", [
        ("speaks: a question already decided is held, citing the decision", r1[0] == 2 and "validated" in r1[1]),
        ("passes: the same question asked again", r2[0] == 0),
        ("silent: a new question", r3 == (0, "")),
    ])


if __name__ == "__main__":
    if "--temoin" in sys.argv:
        sys.exit(temoin())
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001
        sys.exit(0)
