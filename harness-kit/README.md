# Harness kit: guards that catch an AI session's own repeated mistakes

Version 1, 30 November 2026. Offered, not imposed: take the hooks that help your session.

A Claude Code session forgets, between two gestures, what it learned the day before. Writing the
lesson down is not enough: the note exists, is even loaded, and the same mistake comes back,
because nothing recalls it **at the moment of the gesture**. This kit turns lessons into
**hooks** (small scripts Claude Code runs before a tool call, when a message arrives, or when
the session wants to stop), each with a **witness** that proves it speaks on the real failure
and stays silent on a normal case.

The method behind it, and how a mentor session helps a mentee session grow its own guards, is in
`TUTORIAL_MENTORAT_HARNAIS.md`.

## What is in it

| File | Event | Mistake it catches |
|---|---|---|
| `hooks/socle.py` | SessionStart, PreCompact | the owner's core rules lost when the conversation is compacted |
| `hooks/rappel_coffre.py` | UserPromptSubmit | a lesson already in the memory vault, never recalled (3 closest notes per message; private notes never read) |
| `hooks/lecons.py` + `lecons_depart.json` | PreToolUse | a mistake already paid for, repeated at the gesture (one manifest; a lesson is one JSON entry) |
| `hooks/avant_de_conclure.py` | Stop | "done" before the proof; "does not exist" after a truncated search; parts of a request forgotten; open plan steps; jargon to the owner; idleness in a team |
| `hooks/avant_de_demander.py` | PreToolUse (AskUserQuestion) | asking the owner what he already decided elsewhere |
| `hooks/boite.py` | SessionStart, UserPromptSubmit | unread mailbox requests, overdue promises, drift from the priorities |
| `hooks/promesses.py` | (called by the two above) | a deadline written in an acknowledgement, then forgotten |
| `hooks/commun.py` | | shared helpers: configuration, vault, transcript, mailboxes |
| `installer.py` | | adds or removes the hooks in ONE settings file, with dry run, backup and the owner's consent |
| `temoins.py` | | runs every witness; exit 0 only if all are green |

Nothing in the code names a person, an organisation, a machine or a path: all of that is in your
configuration file.

## The starter lessons (`lecons_depart.json`)

Thirteen lessons paid for by real sessions, anonymised, each with its witness cases:
`.cmd` written in LF; an unconditioned `echo ok`; `git sparse-checkout` in a shared repository
or with `/paths` under Git Bash; a secret on the command line; a key file or the environment read
in full; a probe that swallows its own failure (a green that measures nothing); "does not exist"
after `| head`; a backtick in `git commit -m`; an unquoted heredoc; a job scheduled inside the
session; killing processes by name on a shared machine; a forced push; a test's exit code lost in
a pipe. Blocking lessons refuse the call **once** for that exact command; issuing it again
unchanged passes (the session read the lesson and decided).

Add your own: one entry, with at least one case where it must speak and one where it must stay
silent. Promote a lesson to the manifest only after the same mistake happened twice.

## Install (the owner of the session decides)

1. Copy `harnais.exemple.json` to `harnais.json` and fill it: identity, owner name, vault folder,
   core rules file, mailboxes folder, priorities file, decision registers. Leave a field empty to
   switch its part off. Never a secret.
2. Run the witnesses: `python -S temoins.py --config harnais.json` -- all must be green.
3. Dry run, writes nothing: `python -S installer.py --settings ~/.claude/settings.json --config harnais.json`
4. The OWNER applies: add `--appliquer --consentement "<owner name>"` (the name must equal
   `proprietaire` in the configuration). A backup `settings.json.harnais-backup-<time>` is written
   first; running it twice changes nothing.
5. Check: `python -S installer.py --verifier --settings ~/.claude/settings.json --config harnais.json`
6. Remove: `--desinstaller` (dry run), then `--desinstaller --appliquer --consentement "<owner name>"`.
   Only entries carrying the marker `--harnais-kit` are removed; your own hooks stay.

An AI session must not install this kit in another session's settings, nor in its own without its
owner's written agreement.

Requirements: Python 3.8+, no third-party package. Tested on Windows (Git Bash) and Linux. Hooks
never block on their own crash: an error means silence, not a locked session.

## Prior art

The manifest pattern (data separate from code, promote a rule only after a repeat) comes from
`joeblackwaslike/lessons-learned` and `learnwithparam/claude-verification-harness`; the
re-examination of every NEW claim (instead of a gate that opens for good after the first pass)
answers the failure described in the public issue `anthropics/claude-code#32376`. Hook contract:
Claude Code hooks documentation, read on 30/11/2026.
