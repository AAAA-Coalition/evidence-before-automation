# -*- coding: utf-8 -*-
"""Dated promises: the session's own ACK or RESPONSE messages that carry a deadline.

MISTAKE IT PREVENTS
  Deadlines written in acknowledgements ("before 18:00Z") were no longer
  followed. Origin (anonymised): a deployment promised for 22:33 was left to a
  session timer that died with the session; nobody saw it, because the guards
  watched the requests RECEIVED, not the promises MADE.

WHAT IT DOES
  The register is not one more file: it is DEDUCED from the mailboxes, the only
  source. For the identity of the configuration (`identite`), it reads the ACK
  and RESPONSE messages that identity sent in the last 7 days (any inbox under
  `boites`), and extracts a deadline: a header field starting with `echeance`
  or `deadline`, otherwise a phrase such as "before 18:00Z", "by 25/11 10:00Z",
  "avant 18:00Z", "d'ici le 25/11 10:00Z", or an ISO date-time. Per
  correlation only the LAST message of the identity counts: a later message on
  the same correlation settles or replaces the promise. A deadline in the past
  is an overdue promise. Never blocks by itself; boite.py and avant_de_conclure.py
  show the overdue ones.

    python -S promesses.py --temoin
    python -S promesses.py [--config harnais.json]      lists the overdue promises
"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import re
import sys
import tempfile
import time

sys.dont_write_bytecode = True  # never leave __pycache__ in a shared repository
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commun  # noqa: E402

UTC = dt.timezone.utc
_HEURE = r"(\d{1,2})[:h](\d{2})\s*Z?"
_DATE = r"(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?"
_RE_PHRASE = re.compile(
    r"\b(?:avant|before|by|d.ici(?:\s+le)?|echeance|deadline|due)\s*:?\s*(?:le\s+|on\s+)?(?:%s\s*(?:a\s+|at\s+)?)?(?:%s)?"
    % (_DATE, _HEURE), re.I)
_RE_ISO = re.compile(r"\b(20\d\d)-(\d\d)-(\d\d)[T ](\d\d):(\d\d)")


def echeance(meta, corps, envoi):
    for k, v in meta.items():
        if k.startswith("echeance") or k.startswith("deadline"):
            m = _RE_ISO.search(v or "")
            if m:
                return dt.datetime(*map(int, m.groups()), tzinfo=UTC)
    texte = commun.normaliser(corps)
    m = _RE_ISO.search(texte)
    if m and re.search(r"(avant|before|by|echeance|deadline|due)\W{0,3}\s*\S{0,6}\s*%s" % re.escape(m.group(0)), texte):
        return dt.datetime(*map(int, m.groups()), tzinfo=UTC)
    for m in _RE_PHRASE.finditer(texte):
        j, mo, an, h, mi = m.groups()
        if not (h or j):
            continue
        base = envoi
        try:
            if j:
                annee = int(an) + (2000 if an and len(an) == 2 else 0) if an else base.year
                d = dt.datetime(annee, int(mo), int(j), int(h or 23), int(mi or 59), tzinfo=UTC)
            else:
                d = base.replace(hour=int(h), minute=int(mi), second=0, microsecond=0)
                if d < base:
                    d += dt.timedelta(days=1)
            return d
        except ValueError:
            continue
    return None


def date_envoi(meta, chemin):
    v = meta.get("timestamp_utc") or ""
    m = _RE_ISO.search(v)
    if m:
        return dt.datetime(*map(int, m.groups()), tzinfo=UTC)
    try:
        return dt.datetime.fromtimestamp(os.path.getmtime(chemin), UTC)
    except OSError:
        return dt.datetime.now(UTC)


def echues(c, maintenant=None):
    """[(deadline, correlation, subject, file)] of overdue promises, oldest first."""
    ident = c.get("identite")
    racine = commun.chemin_cfg(c, "boites")
    if not ident or not racine:
        return []
    maintenant = maintenant or dt.datetime.now(UTC)
    derniers = {}
    for p in commun.messages_recents(racine, 24 * 7):
        meta, corps = commun.entete(p, 20000)
        if meta.get("sender_conversation_id") != ident:
            continue
        cor = meta.get("correlation_id") or p
        envoi = date_envoi(meta, p)
        if cor not in derniers or envoi > derniers[cor][0]:
            derniers[cor] = (envoi, meta, corps, p)
    sortie = []
    for cor, (envoi, meta, corps, p) in derniers.items():
        if (meta.get("message_type") or "").upper() not in ("ACK", "RESPONSE"):
            continue
        e = echeance(meta, corps, envoi)
        if e and e < maintenant:
            sortie.append((e, cor, meta.get("subject") or "", p))
    return sorted(sortie)


def main():
    c = commun.config()
    L = echues(c)
    if not L:
        print("No overdue promise for %s." % (c.get("identite") or "(no identity configured)"))
        return 0
    for e, cor, sujet, p in L:
        print("OVERDUE since %s  %s  %s" % (e.strftime("%d/%m %H:%MZ"), cor, sujet[:80]))
    return 0


def temoin():
    d = tempfile.mkdtemp(prefix="harnais_promesses_")
    moi, autre = "conv-owner-001", "conv-partner-001"
    inbox = os.path.join(d, "boxes", autre, "inbox")
    os.makedirs(inbox)
    hier = (dt.datetime.now(UTC) - dt.timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    def msg(nom, typ, cor, corps, ts=hier):
        io.open(os.path.join(inbox, nom), "w", encoding="utf-8").write(
            "---\nmessage_type: %s\ncorrelation_id: %s\nsender_conversation_id: %s\ntimestamp_utc: '%s'\nsubject: %s\n---\n%s\n"
            % (typ, cor, moi, ts, cor, corps))
    msg("a.md", "ACK", "CORR-LATE", "I will deploy it before 10:00Z.")
    msg("b.md", "ACK", "CORR-SETTLED", "I will deploy it before 10:00Z.")
    msg("c.md", "STATUS", "CORR-SETTLED", "Deployed, proof attached.",
        ts=(dt.datetime.now(UTC) - dt.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    msg("d.md", "ACK", "CORR-NODATE", "Received, I look at it.")
    cfg = {"identite": moi, "boites": os.path.join(d, "boxes"), "_dossier": d}
    L = echues(cfg)
    cors = [x[1] for x in L]
    return commun.temoin_rapport("promesses", [
        ("speaks: an ACK whose deadline has passed is overdue", "CORR-LATE" in cors),
        ("silent: a later message on the same correlation settles it", "CORR-SETTLED" not in cors),
        ("silent: an ACK without a deadline", "CORR-NODATE" not in cors),
        ("silent: no identity configured", echues({"boites": cfg["boites"]}) == []),
    ])


if __name__ == "__main__":
    if "--temoin" in sys.argv:
        sys.exit(temoin())
    try:
        sys.exit(main())
    except Exception as exc:  # noqa: BLE001
        print("NOT MEASURED: %s" % exc)
        sys.exit(3)
