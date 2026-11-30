# -*- coding: utf-8 -*-
"""SessionStart / UserPromptSubmit: unread mailbox messages, overdue promises, priority anchor.

MISTAKE IT PREVENTS
  A session works turn by turn: it only sees a message if it thinks of looking.
  Origin (anonymised): 13 messages received, 4 of them requests waiting for an
  answer, stayed unseen until the human owner said "go and look". The channel
  worked; nobody went to fetch. A second origin: the session drifted away from
  the owner's priorities during a long day, and the owner had to restate them.

WHAT IT DOES
  - reads <boites>/<identite>/inbox/*.md (one Markdown file per message, with a
    header that has message_type, sender_conversation_id, subject);
  - lists the messages not shown yet in this session (state kept per session),
    REQUESTs first, at most 8 lines;
  - adds the overdue promises of the identity (promesses.py);
  - at SessionStart, adds the first lines of the priority anchor (`ancre`).
  Silent when there is nothing new. No network, local files only.

    python -S boite.py --temoin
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
import promesses  # noqa: E402


def nouveaux(c, sid):
    ident = c.get("identite")
    racine = commun.chemin_cfg(c, "boites")
    if not ident or not racine:
        return []
    d = os.path.join(racine, ident, "inbox")
    if not os.path.isdir(d):
        return []
    e = commun.etat("boite_vus", sid)
    vus = set(commun.lire_etat(e, []))
    noms = sorted(n for n in os.listdir(d) if n.endswith(".md"))
    neufs = [n for n in noms if n not in vus]
    commun.ecrire_etat(e, sorted(vus | set(noms))[-3000:])
    sortie = []
    for n in neufs:
        meta, _ = commun.entete(os.path.join(d, n))
        sortie.append(((meta.get("message_type") or "?").upper(), meta.get("sender_conversation_id") or "?",
                       meta.get("subject") or n))
    sortie.sort(key=lambda x: (x[0] != "REQUEST", x[1]))
    return sortie


def ancre(c):
    p = commun.chemin_cfg(c, "ancre")
    if not p:
        return ""
    try:
        with io.open(p, encoding="utf-8-sig", errors="replace") as f:
            return "\n".join(f.read().strip().splitlines()[:int(c.get("ancre_lignes") or 8)])
    except OSError:
        return ""


def main():
    c = commun.config()
    charge = commun.lire_charge()
    ev = charge.get("hook_event_name") or "UserPromptSubmit"
    sid = charge.get("session_id") or ""
    blocs = []
    N = nouveaux(c, sid)
    if N:
        lignes = ["MAILBOX: %d new message(s) for %s (requests first):" % (len(N), c.get("identite"))]
        lignes += ["- %s from %s: %s" % (t, s, sujet[:100]) for t, s, sujet in N[:8]]
        if len(N) > 8:
            lignes.append("- ... and %d more" % (len(N) - 8))
        blocs.append("\n".join(lignes))
    E = promesses.echues(c)
    if E:
        blocs.append("OVERDUE PROMISES (keep them, or re-date them with a new ACK that says why):\n" + "\n".join(
            "- due %s  %s  %s" % (e.strftime("%d/%m %H:%MZ"), cor, s[:80]) for e, cor, s, _ in E[:5]))
    if ev == "SessionStart":
        a = ancre(c)
        if a:
            blocs.append("PRIORITY ANCHOR (re-read before starting anything else):\n" + a)
    if blocs:
        commun.contexte(ev, "\n\n".join(blocs)[:4000])
    return 0


def temoin():
    d = tempfile.mkdtemp(prefix="harnais_boite_")
    inbox = os.path.join(d, "boxes", "conv-owner-001", "inbox")
    os.makedirs(inbox)
    io.open(os.path.join(d, "anchor.md"), "w", encoding="utf-8").write("1. Proposals first.\n2. Then infrastructure.")
    cfg = os.path.join(d, "h.json")
    json.dump({"identite": "conv-owner-001", "boites": "boxes", "ancre": "anchor.md"}, io.open(cfg, "w", encoding="utf-8"))
    env = dict(os.environ, HARNAIS_ETAT=d)

    def run(ev):
        p = subprocess.run([sys.executable, "-S", __file__, "--config", cfg],
                           input=json.dumps({"hook_event_name": ev, "session_id": "t"}).encode(),
                           capture_output=True, timeout=20, env=env)
        return p.returncode, p.stdout.decode("utf-8", "replace")

    r0 = run("UserPromptSubmit")
    io.open(os.path.join(inbox, "20261130T080000Z_REQUEST_x.md"), "w", encoding="utf-8").write(
        "---\nmessage_type: REQUEST\nsender_conversation_id: conv-partner-001\nsubject: Please review the budget\n---\nbody")
    r1 = run("UserPromptSubmit")
    r2 = run("UserPromptSubmit")
    r3 = run("SessionStart")
    return commun.temoin_rapport("boite", [
        ("silent: empty inbox, no anchor on a message", r0 == (0, "")),
        ("speaks: a new REQUEST is shown", "Please review the budget" in r1[1] and "REQUEST" in r1[1]),
        ("silent: the same message is not shown twice", r2 == (0, "")),
        ("speaks: the anchor at session start", "Proposals first" in r3[1]),
    ])


if __name__ == "__main__":
    if "--temoin" in sys.argv:
        sys.exit(temoin())
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001
        sys.exit(0)
