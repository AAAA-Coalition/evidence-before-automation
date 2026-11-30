# -*- coding: utf-8 -*-
"""Shared helpers for the harness kit hooks (harnais-kit, 30/11/2026).

Every hook of the kit reads ONE configuration file (JSON) that holds what is
specific to a session: its identity, its memory vault, its lesson manifest,
its mailboxes, its plan. Nothing about a given person or organisation is
written in the code.

Configuration lookup, first found wins:
  1. --config <path> on the hook command line (the installer writes it);
  2. the HARNAIS_CONFIG environment variable;
  3. harnais.json next to the kit (one folder above hooks/).
A missing or unreadable configuration never blocks: the hook stays silent.

Contract with Claude Code (hooks documentation, read 30/11/2026):
  - SessionStart / UserPromptSubmit / PreToolUse may add context through
    {"hookSpecificOutput": {"hookEventName": ..., "additionalContext": ...}};
  - exit code 2 with a message on stderr blocks a PreToolUse call or a Stop;
  - any other failure is non-blocking. A guard that crashes must not lock a
    session, so every hook catches its own errors and exits 0.
"""
from __future__ import annotations

import io
import json
import os
import re
import sys
import tempfile
import time
import unicodedata

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MOTS_VIDES = set("""
a au aux avec ce ces cette dans de des du elle en et est il ils je la le les leur lui ma mais me
mes moi mon ne nos notre nous on ou par pas pour qu que qui sa se ses son sur ta te tes toi ton tu
un une vos votre vous plus tout tous fait faire etre avoir sont comme aussi bien encore deja
the and for with that this from have has was were are you your our not but all any can will
into about what when where which there their then than them they its also just more some been
""".split())


def config():
    chemin = None
    if "--config" in sys.argv:
        i = sys.argv.index("--config")
        if i + 1 < len(sys.argv):
            chemin = sys.argv[i + 1]
    chemin = chemin or os.environ.get("HARNAIS_CONFIG") or os.path.join(KIT, "harnais.json")
    try:
        with io.open(os.path.expanduser(chemin), encoding="utf-8-sig") as f:
            c = json.load(f)
    except (OSError, ValueError):
        return {}
    c["_dossier"] = os.path.dirname(os.path.abspath(os.path.expanduser(chemin)))
    return c


def chemin_cfg(c, cle, defaut=None):
    """A path from the configuration: ~ and $VARS expanded, relative to the config file."""
    v = c.get(cle) or defaut
    if not v:
        return None
    v = os.path.expandvars(os.path.expanduser(str(v)))
    if not os.path.isabs(v):
        pres = os.path.join(c.get("_dossier") or KIT, v)
        # a relative name that is not next to the configuration may be a file of the kit itself
        v = pres if os.path.exists(pres) or not os.path.exists(os.path.join(KIT, v)) else os.path.join(KIT, v)
    return v


def lire_charge():
    try:
        return json.loads(sys.stdin.buffer.read().decode("utf-8-sig", "replace") or "{}")
    except Exception:  # noqa: BLE001
        return {}


def contexte(evenement, texte):
    """Add text to the session context (SessionStart, UserPromptSubmit, PreToolUse)."""
    if not texte:
        return
    sys.stdout.write(json.dumps({"hookSpecificOutput": {
        "hookEventName": evenement, "additionalContext": texte}}, ensure_ascii=False))


def bloquer(message):
    sys.stderr.write(message.rstrip() + "\n")
    return 2


def etat(nom, session=""):
    d = os.environ.get("HARNAIS_ETAT") or os.path.join(tempfile.gettempdir(), "harnais_kit")
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        pass
    sid = re.sub(r"[^A-Za-z0-9_-]", "", str(session or "x"))[:64]
    return os.path.join(d, "%s_%s.json" % (nom, sid))


def lire_etat(chemin, defaut):
    try:
        with io.open(chemin, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defaut


def ecrire_etat(chemin, valeur):
    try:
        with io.open(chemin, "w", encoding="utf-8") as f:
            json.dump(valeur, f)
    except OSError:
        pass


def normaliser(texte):
    t = unicodedata.normalize("NFKD", str(texte or "").lower())
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"[’'`]", " ", t)


def mots(texte, minimum=4):
    return {m for m in re.findall(r"[a-z0-9][a-z0-9_.-]*[a-z0-9]", normaliser(texte))
            if len(m) >= minimum and m not in MOTS_VIDES}


def present(motif, texte):
    """Whole-word (or whole-phrase) match on normalised text."""
    return re.search(r"(?<![a-z0-9])%s(?![a-z0-9])" % re.escape(motif), texte) is not None


# --- memory vault -----------------------------------------------------------

def _frontmatter(texte):
    meta = {}
    if texte.startswith("---"):
        fin = texte.find("\n---", 3)
        if fin > 0:
            for ligne in texte[3:fin].splitlines():
                m = re.match(r"\s*([A-Za-z_]+)\s*:\s*(.*)$", ligne)
                if m:
                    meta[m.group(1).lower()] = m.group(2).strip().strip('"').strip("'")
            texte = texte[fin + 4:]
    return meta, texte


def fiches(c):
    """Notes of the vault: (file, name, description, head words, body words).

    Private notes are never read: a note is private when its frontmatter says
    `private: true` (or `prive: true`), or when its file name matches the
    configuration's `motif_prive` regex (default: a `private` or `prive` part)."""
    coffre = chemin_cfg(c, "coffre")
    if not coffre or not os.path.isdir(coffre):
        return []
    motif = c.get("motif_prive") or r"(^|[._-])(prive|private)([._-]|$)"
    sortie = []
    for nom in sorted(os.listdir(coffre)):
        if not nom.endswith(".md") or re.search(motif, nom, re.I):
            continue
        try:
            with io.open(os.path.join(coffre, nom), encoding="utf-8", errors="replace") as f:
                brut = f.read(6000)
        except OSError:
            continue
        meta, corps = _frontmatter(brut)
        if normaliser(meta.get("private") or meta.get("prive") or "") in ("true", "oui", "yes", "1"):
            continue
        titre = meta.get("name") or nom[:-3]
        desc = meta.get("description") or ""
        if not desc:
            lignes = [x for x in corps.strip().splitlines() if x.strip()]
            desc = lignes[0][:200] if lignes else ""
        sortie.append((nom, titre, desc, mots(titre.replace("-", " ") + " " + desc), mots(corps[:2500])))
    return sortie


def rappeler(c, requete, n=3, seuil=3):
    """Keyword recall: 2 points per query word in name/description, 1 per other word in the body."""
    q = mots(requete)
    if len(q) < 2:
        return []
    notes = []
    for nom, titre, desc, tete, corps in fiches(c):
        communs_tete = q & tete
        communs_corps = (q & corps) - communs_tete
        score = 2 * len(communs_tete) + len(communs_corps)
        if score >= seuil and len(communs_tete | communs_corps) >= 2:
            notes.append((score, nom, desc))
    notes.sort(key=lambda x: (-x[0], x[1]))
    return notes[:n]


# --- transcript ---------------------------------------------------------------

def derniers_messages(transcript, role, n=1):
    """The last `n` text messages of `role` ("assistant" or "user") in the JSONL transcript."""
    if not transcript or not os.path.isfile(transcript):
        return []
    try:
        with io.open(transcript, encoding="utf-8", errors="replace") as f:
            lignes = f.readlines()[-600:]
    except OSError:
        return []
    sortie = []
    for ligne in reversed(lignes):
        try:
            o = json.loads(ligne)
        except ValueError:
            continue
        if o.get("type") != role:
            continue
        contenu = (o.get("message") or {}).get("content")
        if isinstance(contenu, str):
            texte = contenu
        else:
            texte = " ".join(str(b.get("text") or "") for b in (contenu or [])
                             if isinstance(b, dict) and b.get("type") == "text")
        if texte.strip():
            sortie.append(texte)
            if len(sortie) >= n:
                break
    return sortie


# --- mailboxes (<root>/<identity>/inbox/*.md, each with a YAML-like header) ---

def entete(chemin, taille=4000):
    try:
        with io.open(chemin, encoding="utf-8", errors="replace") as f:
            brut = f.read(taille)
    except OSError:
        return {}, ""
    return _frontmatter(brut)


def messages_recents(racine, heures):
    """All inbox messages under the mailbox root, modified in the last `heures` hours."""
    if not racine or not os.path.isdir(racine):
        return []
    limite = time.time() - heures * 3600
    sortie = []
    for boite in os.listdir(racine):
        d = os.path.join(racine, boite, "inbox")
        if not os.path.isdir(d):
            continue
        for nom in os.listdir(d):
            p = os.path.join(d, nom)
            try:
                if nom.endswith(".md") and os.path.getmtime(p) >= limite:
                    sortie.append(p)
            except OSError:
                pass
    return sortie


def temoin_rapport(nom, resultats):
    """Print a witness report; return 0 only when every case passed."""
    ok = all(r for _, r in resultats)
    for libelle, r in resultats:
        print("  %s  %s" % ("PASS " if r else "ECHEC", libelle))
    print("%s : %s" % (nom, "TEMOIN VERT" if ok else "TEMOIN ROUGE"))
    return 0 if ok else 1
