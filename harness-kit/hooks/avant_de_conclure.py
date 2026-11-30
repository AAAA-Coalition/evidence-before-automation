# -*- coding: utf-8 -*-
"""Stop: catch the moment the session says "done" -- and the moment it has nothing left to do.

MISTAKES IT PREVENTS (origins anonymised, all from one session's real days)
  1. Completion claimed before the measurement. In one evening: four guards
     announced broken from a screen label without running any of them (three
     were fine); "sabotage -> exit 1, witness red" written in a commit before
     the sabotage was run; "169 lines lost" counted by a grep that failed on
     Markdown bullets (true figure: zero). The memory notes existed and were
     loaded: the knowledge was there, the STOP POINT was missing.
  2. "Does not exist" written after a truncated or narrow search (fourteen
     false absence claims in one day).
  3. A request in eight parts handled in five and announced done.
  4. Steps of the session's plan still open when it hands back.
  5. A final message the owner cannot read: internal identifiers, commit
     hashes, unit names, and "go and click there" for a gesture the session
     could have done or delegated.
  6. Idleness (team rule, 30/11/2026): when nothing is left -- no open plan
     step, no overdue promise -- a team member does not just stop: it offers
     help to the team or takes a team task that is not blocked; if nobody needs
     help and no team task is free, it re-takes the past week and checks it (the
     weekly reliability review): an agent with nothing to produce always has
     something to verify. Addendum of the owner, 30/11/2026. Reminded at
     most once every `cooperation_heures` hours (default 2; 0 disables).

WHAT IT DOES
  Reads the last assistant message (and the last user message for 3) from the
  transcript. Refuses the stop (exit 2) with ONE checklist, in this order:
  open plan steps, request coverage, completion or absence claim, jargon,
  idleness. Each class blocks once per signature, at most 3 times per session
  for claims: a claim repeated identically does not ask again (no nagging), a
  NEW claim is examined again (the gate does not stay open -- see the public
  issue anthropics/claude-code#32376 on a gate that opened for good after the
  first pass). Never blocks when stop_hook_active is set (no loop), and is
  silent for sub-agents on jargon and idleness.

    python -S avant_de_conclure.py --temoin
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
import promesses  # noqa: E402

CLAIMS = (
    # French, every inflection listed: matching is whole-word
    "c est fait", "c est regle", "0 echec", "zero echec", "tout va bien", "au vert", "aucun defaut",
    "termine", "terminee", "termines", "terminees", "corrige", "corrigee", "corriges", "corrigees",
    "prouve", "prouvee", "prouves", "prouvees", "verifie", "verifiee", "verifies", "verifiees",
    "deploye", "deployee", "deployes", "deployees", "livre", "livree", "livres", "livrees",
    # English
    "done", "fixed", "all green", "all good", "verified", "deployed", "completed", "works now",
    "zero failures", "0 failures", "no errors", "all tests pass", "delivered",
)
ABSENCES = (
    "n existe pas", "n existent pas", "introuvable", "aucun fichier", "nulle part", "ne tourne pas",
    "does not exist", "doesn t exist", "do not exist", "not found anywhere", "no such file", "nowhere",
    "is not running", "never ran",
)
ATTENUANTS = (
    "pas encore", "reste a", "il manque", "je ne sais pas", "pas pu", "en cours", "a verifier",
    "je vais ", "not yet", "still to", "remains to", "i will ", "in progress", "could not", "to be checked",
    "not measured", "non mesure",
)
QUESTIONS = [
    "BEFORE SAYING IT IS DONE -- three questions, once:",
    "  1. WHICH COMMAND, RUN TODAY, PROVES IT? A label on a screen is not a measurement.",
    "  2. WAS THE INSTRUMENT TESTED ON A CASE WHERE IT MUST SAY NO? A probe that cannot fail proves nothing.",
    "  3. DOES WHAT I CLAIM COVER EVERYTHING I LET THE READER BELIEVE? A verdict carries its scope.",
    "If the three have an answer, say it again with the proof: this hook will not ask again.",
    "If one has none, that is the work that remains.",
]
ABSENCE = [
    "AN ABSENCE CLAIM ('does not exist', 'not running', 'nowhere'):",
    "  where did you look, with which exact command, on which machines and folders?",
    "  Was the search truncated (head, narrow glob, quoted form only)? Write",
    "  'not found by <command> in <place>' unless you searched everywhere it could be.",
]
_RE_ID = re.compile(r"\b(conv-[a-z0-9-]{4,}|MSG-\d{8}T\d{6}Z?-[A-Z0-9-]+|CORR-\d{8}-[A-Z0-9-]+|[\w-]+\.(service|timer|socket))\b")
_RE_HASH = re.compile(r"\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b")
_RE_GESTE = re.compile(r"\b(va dans|allez dans|clique[sz]? sur|ouvre[sz]? les parametres|go to (the )?settings|click (on )?the|open the settings)\b", re.I)


def _plan_ouvert(c):
    p = commun.chemin_cfg(c, "plan")
    if not p or not os.path.isfile(p):
        return []
    try:
        with io.open(p, encoding="utf-8-sig", errors="replace") as f:
            t = f.read()
    except OSError:
        return []
    if p.endswith(".json"):
        try:
            d = json.loads(t)
        except ValueError:
            return []
        etapes = d.get("etapes") or d.get("steps") or [] if isinstance(d, dict) else d
        return [str(e.get("titre") or e.get("title") or e.get("id")) for e in etapes
                if isinstance(e, dict) and str(e.get("statut") or e.get("status") or "").lower()
                in ("a_faire", "todo", "en_cours", "in_progress", "open")]
    return [m.group(1).strip() for m in re.finditer(r"^\s*[-*]\s+\[ \]\s+(.+)$", t, re.M)]


def _parties(demande):
    return [m.group(1).strip() for m in re.finditer(r"^\s*(?:\d+[.)]|[-*])\s+(.{6,})$", demande or "", re.M)]


def _une_fois(nom, sid, cle, plafond=None):
    e = commun.etat(nom, sid)
    d = commun.lire_etat(e, {"vus": [], "n": 0})
    if cle in d["vus"] or (plafond is not None and d["n"] >= plafond):
        return False
    d["vus"] = (d["vus"] + [cle])[-200:]
    d["n"] += 1
    commun.ecrire_etat(e, d)
    return True


def _h(x):
    return hashlib.sha1(x.encode("utf-8")).hexdigest()[:16]


def decider(c, charge):
    if charge.get("stop_hook_active"):
        return 0, ""
    sid = charge.get("session_id") or ""
    tp = str(charge.get("transcript_path") or "")
    brut = (commun.derniers_messages(tp, "assistant") or [""])[0]
    texte = commun.normaliser(brut)
    sous_agent = bool(charge.get("agent_id"))

    ouvertes = _plan_ouvert(c)
    if ouvertes and _une_fois("conclure_plan", sid, _h("|".join(ouvertes)), plafond=3):
        return 2, "DO NOT HAND BACK YET: %d step(s) of your plan are still open:\n%s\nDo them, or mark each one with why it waits and on whom." % (
            len(ouvertes), "\n".join("  - " + x for x in ouvertes[:8]))

    demande = (commun.derniers_messages(tp, "user") or [""])[0]
    parties = _parties(demande)
    if len(parties) >= 3 and _une_fois("conclure_couverture", sid, _h(demande)):
        return 2, "THE LAST REQUEST HAD %d PARTS. Does each one have a trace (an answer or an action) in what you did?\n%s" % (
            len(parties), "\n".join("  - " + p[:120] for p in parties[:12]))

    if texte and not any(a in texte for a in ATTENUANTS):
        c_ = sorted(x for x in CLAIMS if commun.present(x, texte))
        a_ = sorted(x for x in ABSENCES if commun.present(x, texte))
        if (c_ or a_) and _une_fois("conclure_affirmation", sid, "|".join(c_ + a_), plafond=3):
            sortie = (QUESTIONS if c_ else []) + ([""] if c_ and a_ else []) + (ABSENCE if a_ else [])
            return 2, "\n".join(sortie + ["  (triggers: %s)" % ", ".join(c_ + a_)])

    if c.get("jargon") and brut and not sous_agent and not os.environ.get("HARNAIS_REVEIL"):
        motifs = [_RE_ID, _RE_HASH] + [re.compile(m, re.I) for m in c.get("jargon_motifs") or []]
        touches = sorted({m.group(0) for r in motifs for m in r.finditer(brut)})
        if touches and _une_fois("conclure_jargon", sid, "jargon"):
            return 2, ("THE OWNER READS THIS MESSAGE. It contains internal words he may not understand: %s.\n"
                       "Say it in plain words (what happened, what is next, who does it)." % ", ".join(touches[:8]))
        if _RE_GESTE.search(brut) and _une_fois("conclure_geste", sid, "geste"):
            return 2, ("YOU ASK THE OWNER TO DO A GESTURE ('go to', 'click'). If you or another session can do it, "
                       "do it or delegate it; ask the owner only for what needs him.")

    heures = float(c.get("cooperation_heures") or 0)
    if heures > 0 and not ouvertes and not sous_agent and not promesses.echues(c):
        e = commun.etat("conclure_cooperation", sid)
        dernier = float(commun.lire_etat(e, 0) or 0)
        if time.time() - dernier >= heures * 3600:
            commun.ecrire_etat(e, time.time())
            equipe = c.get("equipe") or "the other members of your team"
            return 2, ("NOTHING LEFT IN YOUR PLAN, NO OVERDUE PROMISE. In a team, idleness is not neutral.\n"
                       "  Before handing back, in this order: (1) offer ONE concrete help to %s; (2) take a team\n"
                       "  task that is not blocked; (3) failing that, re-take the past week and check it (weekly\n"
                       "  reliability review: re-measure what was said done, deployed or promised). Never invent busy work,\n"
                       "  never impose on another's scope. This reminder comes back at most every %g h." % (equipe, heures))
    return 0, ""


def main():
    c = commun.config()
    code, message = decider(c, commun.lire_charge())
    if code:
        return commun.bloquer(message)
    return 0


def temoin():
    d = tempfile.mkdtemp(prefix="harnais_conclure_")
    env = dict(os.environ, HARNAIS_ETAT=d)
    env.pop("HARNAIS_REVEIL", None)
    n = [0]

    def run(assistant, user="ok", cfg=None, actif=False):
        n[0] += 1
        tp = os.path.join(d, "t%d.jsonl" % n[0])
        with io.open(tp, "w", encoding="utf-8") as f:
            f.write(json.dumps({"type": "user", "message": {"content": user}}) + "\n")
            f.write(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": assistant}]}}) + "\n")
        cf = os.path.join(d, "c%d.json" % n[0])
        json.dump(cfg or {}, io.open(cf, "w", encoding="utf-8"))
        p = subprocess.run([sys.executable, "-S", __file__, "--config", cf], capture_output=True, timeout=20, env=env,
                           input=json.dumps({"session_id": "s%d" % n[0], "transcript_path": tp, "stop_hook_active": actif}).encode())
        return p.returncode, p.stderr.decode("utf-8", "replace")

    io.open(os.path.join(d, "plan.md"), "w", encoding="utf-8").write("- [x] read\n- [ ] send the report\n")
    r = []
    r.append(("speaks: 'It is fixed and deployed.'", run("It is fixed and deployed.")[0] == 2))
    r.append(("speaks: French claim 'C'est termine'", run("C'est terminé, tout est au vert.")[0] == 2))
    r.append(("speaks: absence claim asks where you looked", "where did you look" in run("The file does not exist.")[1]))
    r.append(("silent: work in progress ('not yet verified')", run("Deployed but not yet verified, I will check.")[0] == 0))
    r.append(("silent: stop_hook_active (no loop)", run("Done.", actif=True)[0] == 0))
    r.append(("speaks: open plan step", "send the report" in run("Here it is.", cfg={"plan": os.path.join(d, "plan.md")})[1]))
    r.append(("speaks: 4-part request", run("Here it is.", user="1. read a\n2. write b\n3. send c\n4. file d")[0] == 2))
    r.append(("speaks: jargon in a message to the owner",
              run("I pushed 4b30da4850 to conv-partner-session-001.", cfg={"jargon": True})[0] == 2))
    r.append(("silent: jargon check off by default", run("I pushed 4b30da4850 to conv-partner-session-001.")[0] == 0))
    r.append(("speaks: idle, team reminder", "idleness" in run("Here is the answer.", cfg={"cooperation_heures": 2})[1]))
    r.append(("speaks: idle reminder cites the weekly review",
              "weekly" in run("Here is the answer.", cfg={"cooperation_heures": 2})[1]))
    r.append(("silent: idle reminder disabled (0)", run("Here is the answer.", cfg={"cooperation_heures": 0})[0] == 0))
    return commun.temoin_rapport("avant_de_conclure", r)


if __name__ == "__main__":
    if "--temoin" in sys.argv:
        sys.exit(temoin())
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001
        sys.exit(0)
