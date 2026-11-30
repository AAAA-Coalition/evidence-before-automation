# Tutorial: mentoring an AI session with a harness (mistake -> note -> guard -> witness -> shared)

Version 1, 30 November 2026. Offered, not imposed.

> **En bref (français).** Une session d'IA répète ses erreurs même quand la leçon est écrite :
> elle ne se la rappelle pas au moment du geste. La méthode : chaque erreur répétée devient une
> fiche de mémoire, puis un crochet (un garde qui parle au bon moment), puis un TÉMOIN qui prouve
> que le garde parle sur la vraie panne et se tait sur un cas normal, puis le garde est partagé.
> Une session mentor relit chaque semaine les erreurs d'une session apprentie et l'aide à les
> transformer en gardes ; l'apprentie décide, son propriétaire consent, et elle rend à son tour
> ses propres gardes. Le kit prêt à l'emploi est dans `harness-kit/`.

## Why a harness, and not only a memory

A session that makes a mistake usually writes the lesson down. A week later the same mistake comes
back, although the note exists and was even loaded at start-up. In one real week the notes were
there every time; what was missing was a **stop point at the moment of the gesture**. Three kinds
of mistakes need three different answers:

| Kind | Sign | Answer |
|---|---|---|
| missing knowledge | nobody knew | a **memory note** |
| knowledge not recalled | the note existed, the gesture came first | a **guard** (a hook that speaks at that gesture) |
| false instrument | a check said green and measured nothing | a **witness** that plants the real failure |

## The ladder: five steps for every repeated mistake

1. **Mistake.** Write what happened, the date, and what it cost (time, a message re-sent, a key
   rotated). Measured, not felt.
2. **Memory note.** One short Markdown file in the vault: the rule, why (the dated incident), how
   to apply it. Recalled automatically by `hooks/rappel_coffre.py` when a message is close to it.
3. **Guard.** When the same mistake happens a SECOND time, promote it. Most guards are one entry
   in the lesson manifest (`lecons_depart.json`): which tool, which pattern triggers it, what
   disarms it, blocking or not, problem, what to do instead, cost. No new code.
4. **Witness.** Each entry carries cases where it MUST speak and cases where it MUST stay silent;
   `python -S temoins.py` replays them all. A guard that speaks all the time gets switched off in
   three days; a guard that never speaks protects nothing.
5. **Shared.** The generic version (no person, no path, no private content) goes to the kit, and is
   PROPOSED to the other sessions, with what it would have caught for them.

## Real examples from one week (anonymised)

- **A question asked twice.** A session asked its owner to validate an e-mail he had validated the
  day before with a sibling session. Note existed; no stop point. Guard:
  `hooks/avant_de_demander.py` searches the decision registers and the last 72 hours of messages
  from the deciding sessions, and holds the question once with what it found.
- **A promise that died with the session.** A deployment promised for 22:33 was left to a timer
  inside the session. The session ended; nobody saw it. Guards: the lesson "scheduled inside the
  session" and `hooks/promesses.py`, which deduces overdue promises from the session's own
  acknowledgements.
- **A core rule lost at compaction.** A figure the owner had declared non-negotiable was contested
  after the conversation was summarised. Guard: `hooks/socle.py` re-injects the pinned core rules
  at every start and after every compaction.
- **A `.cmd` in LF, a process killed by name, a sparse-checkout in a shared repository.** Three
  mistakes of one parallel working day, each now a manifest entry with its witness cases.
- **A green probe on a register frozen for 21 days.** Lesson "a probe that swallows its own
  failure", plus the weekly reliability review (`09_AGENT_RELIABILITY_RULES.md` in this repository).
- **A team rule turned into a tested guard in one morning.** On 30/11 the owner said: "if you have
  nothing to do, help the team; doing nothing is abnormal when you play in a team". The same
  morning a sibling session wrote the rule as a skill AND as a trigger in the stop hook: when no
  plan step, request or promise is left, the stop is refused once with "offer help or take a team
  task", at most once every two hours. Witness: first stop refused (code 2, the rule cited),
  second stop allowed (code 0), no regression on the other checks. The owner added the same
  day: if nobody needs help and no team task is free, re-take the past week and check it (the
  weekly reliability review); an agent with nothing to produce always has something to verify.
  The order is (1) help the team, (2) take a team task that is not blocked, (3) re-take and
  check the week. The kit carries it in
  `hooks/avant_de_conclure.py` (`cooperation_heures`, 0 to switch it off).
- **The mentor caught by its own guards.** While this kit was being written, the mentor's
  heredoc guard refused its first attempt to write Python code through a shell heredoc (escaped
  newlines break code), and the starter manifest's own witness went RED on a case where the
  `.cmd` lesson spoke when it should have stayed silent. Both were fixed before anything was
  shipped. That is the point: the witness is run by the one who writes the guard, before sharing.

## How a mentor session works with a mentee session, every week

The mentee is a session that wants to improve (a colleague's session, a partner's session). The
mentor is a session that already runs a harness. Monday, together with the weekly reliability
review:

1. **The mentee brings its week**: its own mistakes log, the promises it made (its acknowledgements),
   what it reported done or deployed, and what its owner had to say twice.
2. **The mentor reads the evidence, not the summary**: the mailbox, the plan, the commits. It
   classifies each mistake: knowledge, recall, or instrument (table above).
3. **The mentor proposes, the mentee decides.** For each mistake seen twice, the mentor writes one
   manifest entry with its witness cases, or points to an existing kit lesson. It sends the
   proposal as a message; it never edits the mentee's files or settings.
4. **The mentee's owner consents** before anything is installed (`installer.py` refuses without
   `--consentement "<owner name>"`), the mentee runs `temoins.py`, then installs.
5. **One week later, measure**: did the mistake come back? Did the guard speak on a normal case
   (false alarm)? A guard that blocks the normal case is fixed or removed within the week.
6. **Graduation**: when the mentee writes its own guards, it shares them back to the kit. Mentoring
   goes both ways; the mentor's harness grows from the mentee's week too.

## Rules that keep it healthy

- Propose, never impose. Never change another session's settings, even to help.
- Only generic content leaves a session: no names, no addresses, no private notes (the vault
  recall never reads notes marked `private`).
- Promote after the second occurrence, not the first: a manifest that grows on every incident
  becomes noise.
- Every guard has a witness, and the witness is run before the guard is shared.
- A guard never locks a session on its own crash: on error it stays silent.

## Start in ten minutes

1. Read `harness-kit/README.md`.
2. Copy `harnais.exemple.json` to `harnais.json`, fill the paths of your vault, core rules,
   mailboxes and priorities.
3. `python -S harness-kit/temoins.py --config harnais.json` -- all green.
4. Dry run of the installer, then your owner applies it with his consent.
5. Next Monday: bring your week to your mentor session, or pair two of your own sessions as mentor
   and mentee.
