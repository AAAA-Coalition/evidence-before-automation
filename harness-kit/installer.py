# -*- coding: utf-8 -*-
"""Install, check or remove the harness kit hooks in ONE Claude Code settings file.

CONSENT FIRST
  This installer changes how a session behaves. It writes NOTHING unless the
  OWNER of that session gives explicit consent: --appliquer together with
  --consentement "<owner name>", and the name must equal `proprietaire` in the
  kit configuration. An AI session must never run --appliquer on another
  session's settings, nor on its own without its owner's written agreement.

    python -S installer.py --settings <settings.json> --config <harnais.json>
          dry run (default): shows what would be added, writes nothing
    python -S installer.py --settings ... --config ... --appliquer --consentement "Owner Name"
          backup <settings>.harnais-backup-<UTC time>, then adds the hooks (idempotent)
    python -S installer.py --settings ... --desinstaller [--appliquer --consentement ...]
          removes ONLY the entries this kit added (marker --harnais-kit), with a backup
    python -S installer.py --verifier --settings ... --config ...
          runs every witness, then lists which kit hooks the settings file calls
    --hooks socle,boite,...   install a subset (default: all)

Every command written carries the marker --harnais-kit, so uninstalling never
touches a hook the owner wrote by hand.
"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import shutil
import subprocess
import sys

KIT = os.path.dirname(os.path.abspath(__file__))
MARQUEUR = "--harnais-kit"

# (hook, event, matcher)
PLAN = [
    ("socle", "SessionStart", "startup|resume|compact"),
    ("socle", "PreCompact", ""),
    ("boite", "SessionStart", "startup|resume|compact"),
    ("boite", "UserPromptSubmit", ""),
    ("rappel_coffre", "UserPromptSubmit", ""),
    ("lecons", "PreToolUse", "Bash|PowerShell|Write|Edit|Read|Grep|CronCreate"),
    ("avant_de_demander", "PreToolUse", "AskUserQuestion"),
    ("avant_de_conclure", "Stop", ""),
]


def arg(nom, defaut=None):
    if nom in sys.argv:
        i = sys.argv.index(nom)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return defaut


def commande(hook, config):
    py = sys.executable.replace("\\", "/")
    script = os.path.join(KIT, "hooks", hook + ".py").replace("\\", "/")
    cfg = os.path.abspath(config).replace("\\", "/")
    return '"%s" -S "%s" --config "%s" %s' % (py, script, cfg, MARQUEUR)


def lire(settings):
    if not os.path.exists(settings):
        return {}
    with io.open(settings, encoding="utf-8-sig") as f:
        return json.load(f)


def ajouter(s, config, choisis):
    ajouts = []
    hooks = s.setdefault("hooks", {})
    for hook, ev, matcher in PLAN:
        if hook not in choisis:
            continue
        cmd = commande(hook, config)
        groupes = hooks.setdefault(ev, [])
        deja = any(MARQUEUR in h.get("command", "") and ("/hooks/%s.py" % hook) in h.get("command", "").replace("\\", "/")
                   for g in groupes if g.get("matcher", "") == matcher for h in g.get("hooks", []))
        if deja:
            continue
        groupe = next((g for g in groupes if g.get("matcher", "") == matcher), None)
        if groupe is None:
            groupe = {"matcher": matcher, "hooks": []} if matcher else {"hooks": []}
            groupes.append(groupe)
        groupe["hooks"].append({"type": "command", "command": cmd, "timeout": 15})
        ajouts.append("%s %s -> %s" % (ev, matcher or "(all)", hook))
    return ajouts


def retirer(s):
    retraits = []
    for ev, groupes in list((s.get("hooks") or {}).items()):
        for g in groupes:
            garde = [h for h in g.get("hooks", []) if MARQUEUR not in h.get("command", "")]
            retraits += ["%s %s" % (ev, h.get("command", "")[-80:]) for h in g.get("hooks", []) if MARQUEUR in h.get("command", "")]
            g["hooks"] = garde
        s["hooks"][ev] = [g for g in groupes if g.get("hooks")]
        if not s["hooks"][ev]:
            del s["hooks"][ev]
    return retraits


def consentement_ok(config):
    nom = (arg("--consentement") or "").strip()
    try:
        with io.open(config, encoding="utf-8-sig") as f:
            proprio = (json.load(f).get("proprietaire") or "").strip()
    except (OSError, ValueError, TypeError):
        proprio = ""
    if not nom or not proprio or nom.lower() != proprio.lower():
        print("REFUSED: --appliquer needs --consentement \"<owner name>\" equal to `proprietaire` in the configuration "
              "(%r). The owner of the session gives this consent, not an AI session." % proprio)
        return False
    return True


def ecrire(settings, s):
    if os.path.exists(settings):
        sauvegarde = "%s.harnais-backup-%s" % (settings, dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
        shutil.copy2(settings, sauvegarde)
        print("backup: " + sauvegarde)
    else:
        os.makedirs(os.path.dirname(os.path.abspath(settings)), exist_ok=True)
    tmp = settings + ".harnais-tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(s, f, ensure_ascii=False, indent=2)
        f.write("\n")
    json.load(io.open(tmp, encoding="utf-8"))  # read back before replacing
    os.replace(tmp, settings)
    print("written: " + settings)


def verifier(settings, config):
    code = subprocess.run([sys.executable, "-S", os.path.join(KIT, "temoins.py"), "--config", config], timeout=300).returncode
    s = lire(settings)
    branches = sorted({os.path.basename(h.get("command", "").split('" -S "')[-1].split('"')[0])
                       for gs in (s.get("hooks") or {}).values() for g in gs for h in g.get("hooks", [])
                       if MARQUEUR in h.get("command", "")})
    print("kit hooks called by %s: %s" % (settings, ", ".join(branches) or "NONE"))
    return code


def main():
    settings = arg("--settings")
    config = arg("--config", os.path.join(KIT, "harnais.json"))
    if not settings:
        print(__doc__)
        return 1
    if "--verifier" in sys.argv:
        return verifier(settings, config)
    s = lire(settings)
    if "--desinstaller" in sys.argv:
        changements = retirer(s)
        titre = "would remove" if "--appliquer" not in sys.argv else "removing"
    else:
        if not os.path.exists(config):
            print("REFUSED: configuration %s not found (copy harnais.exemple.json and fill it)." % config)
            return 1
        choisis = set((arg("--hooks") or ",".join(h for h, _, _ in PLAN)).split(","))
        changements = ajouter(s, config, choisis)
        titre = "would add" if "--appliquer" not in sys.argv else "adding"
    print("%s %d hook entr%s in %s:" % (titre, len(changements), "y" if len(changements) == 1 else "ies", settings))
    for c in changements:
        print("  - " + c)
    if "--appliquer" not in sys.argv:
        print("DRY RUN: nothing written. The owner adds --appliquer --consentement \"<owner name>\".")
        return 0
    if not changements:
        print("nothing to change.")
        return 0
    if not consentement_ok(config):
        return 2
    ecrire(settings, s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
