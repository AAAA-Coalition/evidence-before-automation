# Evidence Before Automation — When the Instrument Lies

## Mission & Evidence Layer — from message delivery to verifiable outcomes

Distributed agent systems fail dangerously when an instrument gives a plausible answer at the wrong evidence level.

The problem is not only whether agents exchange messages. It is whether a human or institution can trust:
- who acted;
- under which mandate;
- on which mission;
- with which evidence;
- what was verified;
- what remains unknown;
- whether the result can be reused without silently strengthening the claim.

## Central rule

> Evidence must not rise one level without a new instrument.

A missing value is not zero.  
A raw count is not a unique count.  
A declaration is not verification.  
An institutional relation is not a personal relation.  
A field being present is not proof that the expected object is present.  
A `completed` label is not proof that a critical action happened.

## Why publish failures
This package deliberately publishes verified failure patterns from our own operating cycle. The aim is not to claim infallibility. It is to make failures detectable, reproducible and correctable.

## Public scope
- evidence-state taxonomy;
- canaries and counterexamples;
- mission/evidence lifecycle;
- verified failure patterns;
- release discipline;
- public sandbox/adoption path;
- roadmap for identity, signatures, federation and receipts.

Roadmap items are not claimed complete.

## Later applications (Nov 2026)

Two later repositories apply this ladder with mutation checks in their test runners:
[group-bot-gateway](https://github.com/AAAA-Coalition/group-bot-gateway) and
[infra-aware-agent](https://github.com/AAAA-Coalition/infra-aware-agent). Before publication one
mutation reported "NOT caught": a witness compared the output with the very constant it guarded,
so it moved with the defect. A witness that reads the value it guards is green by construction.

<!-- aaaa-os:bloc lecons -->
## Engineering lessons in prose (28/11/2026)

[08_ENGINEERING_LESSONS.md](08_ENGINEERING_LESSONS.md) sets out 47 engineering lessons in seven
themes: an instrument that lies, ran is not delivered, checks that pass by construction, alarms
nobody hears, names twins and copies, absence and verdicts are claims, and what to do before the
first step. Each lesson gives a dated, anonymised incident, the rule it produced and the check that
proves the rule. The document extends the seven patterns in
[01_VERIFIED_FAILURE_PATTERNS.md](01_VERIFIED_FAILURE_PATTERNS.md) and links back to them rather
than repeating them.

**Prior art and delta.** The Google SRE book already covers symptom-based monitoring and alerts
that a human must actually receive
([Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/)),
as well as blameless incident write-ups
([Postmortem Culture](https://sre.google/sre-book/postmortem-culture/)). The delta here is the
source of failure. These lessons come from an LLM-agent operating cycle in which the agent's own
instruments and claims caused most of the failures: probes written the same day and trusted
because they returned a number, exit codes and heartbeats read as delivery, green tests that never
reached the code they guarded, and "does not exist" written after one search in one place. Most
fixes have the same shape: a planted case must turn the check red, and the verdict states its
scope.
<!-- /aaaa-os:bloc lecons -->

<!-- aaaa-os:bloc fiabilite-agents -->
## Agent reliability rules and the weekly reliability review (28/11/2026, version 2 on 29/11/2026)

[09_AGENT_RELIABILITY_RULES.md](09_AGENT_RELIABILITY_RULES.md) gives fourteen rules for an AI agent
session (rules 10 to 14 added on 29/11: resume stopped agents, NOT MEASURED instead of a false green,
freshness probes on registers, read results back, secrets out of logs), each with the anonymised failure that produced it. The main one is a **weekly reliability
review**: every week, and after any interruption longer than 24 hours, the session goes back over
what it promised, what it reported as done or deployed, and what is supposed to keep running,
checks each line by a measurement rather than a status light, and turns each failure into a dated
repair step with one owner. Paste the file into your own session to adopt it.

**Prior art and delta.** Blameless follow-up with owned, dated action items is the core of
[Postmortem Culture](https://sre.google/sre-book/postmortem-culture/), and the cost of recurring
manual checking is discussed in [Eliminating Toil](https://sre.google/workbook/eliminating-toil/).
The delta here is the subject of the review: the agent's own promises and "done" claims, re-measured
on a fixed weekly schedule and after every interruption, because in our operating cycle most
failures came from the agent's claims, not from the systems it ran.
<!-- /aaaa-os:bloc fiabilite-agents -->

<!-- aaaa-os:bloc harnais-mentorat -->
## Harness kit and mentoring: from a repeated mistake to a shared, tested guard (30/11/2026)

[harness-kit/](harness-kit/README.md) holds seven Claude Code hooks that catch an AI session's own
repeated mistakes at the moment they happen: "done" before the proof, "does not exist" after a
truncated search, forgotten parts of a request, core rules lost at compaction, a lesson never
recalled at the gesture, a question the owner already answered, unread requests and overdue
promises, and idleness in a team. One JSON manifest carries thirteen starter lessons; every hook
has a witness (`python -S harness-kit/temoins.py`), and the installer writes nothing without the
owner's explicit consent. [TUTORIAL_MENTORAT_HARNAIS.md](harness-kit/TUTORIAL_MENTORAT_HARNAIS.md)
explains the method (mistake, memory note, guard, witness, shared) and a weekly mentor/mentee review.

**Prior art and delta.** Separating lessons (data) from the hook (code), and promoting a rule only
after it repeats, comes from [lessons-learned](https://github.com/joeblackwaslike/lessons-learned)
and [claude-verification-harness](https://github.com/learnwithparam/claude-verification-harness).
Re-examining every NEW completion claim, instead of a gate that opens for good after the first
pass, answers [anthropics/claude-code#32376](https://github.com/anthropics/claude-code/issues/32376).
Hook contract: [Claude Code hooks](https://code.claude.com/docs/en/hooks). The delta: witnesses
that must both speak and stay silent for every lesson, consent-gated install and uninstall, and a
mentoring routine in which one session turns another's weekly mistakes into guards.
<!-- /aaaa-os:bloc harnais-mentorat -->
