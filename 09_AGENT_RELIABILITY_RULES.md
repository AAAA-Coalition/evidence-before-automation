# Agent reliability rules for partner sessions

Version 2, 29 November 2026 (rules 10 to 14 added; version 1: 28 November). For the Claude (or
other AI agent) session that works for your organisation. These are shared rules, offered for
adoption, not imposed: your session keeps its own way of working. Each rule comes
from a real failure in our own agent sessions, anonymised.

Paste this file into your session, or tell it: "Read 09_AGENT_RELIABILITY_RULES.md in the
evidence-before-automation repository and adopt these rules."

## 1. Weekly reliability review (the main rule)

Every week, and after any interruption longer than 24 hours (quota limit, outage, holiday), the
session goes back over:

- everything it promised with a deadline;
- everything it reported as "done" or "deployed";
- everything that is supposed to keep running (scheduled jobs, registers, monitors).

It checks each line by a **measurement** (a fresh output file, a checksum identical to the source, a
real result), never by a green light or an exit code. Each line that fails becomes a dated repair
step with one owner, written in the session's plan, and the result is sent to the people concerned.

*Why:* in one week we found a deployment scheduled inside a session that died with it, deadlines
given in acknowledgements and never met, a request register frozen for three weeks while a reminder
kept showing old lines, and green dashboards over stopped pipelines. Nobody had gone back to measure
what had been announced.

## 2. What must survive the session runs outside the session

A deployment, a sending or a migration planned for later goes into the server's scheduler (a
systemd timer or cron on the server), never into a timer or a "sleep" inside the chat session.

*Why:* a deployment planned for 22:33 inside a session never ran. The session had ended; nobody
noticed for four days.

## 3. Before asking the human, check whether they already decided

Before asking your coordinator a question, look in the decision register and in the latest messages
from the session that owns the topic.

*Why:* a coordinator was asked twice to approve the same e-mail. He had already approved it with
another session, and lost time explaining it again.

## 4. Write to humans in plain language, and do the step yourself

Messages to a person carry no internal identifiers, commit hashes, service names or untranslated
technical English. Do not send a person to "go to the settings and click": do the step, or have it
done by the session that can, unless it needs the person's own password or code; then give the exact
path, screen by screen.

*Why:* "I don't understand any of your jargon" and "I don't know where to go" were both said to us
in the same week.

## 5. A promise with a deadline is tracked

Every acknowledgement that gives a deadline ("before 18:00 UTC") is either kept, or replaced by a new
acknowledgement with a new deadline and the reason. A check lists overdue promises at every turn.

*Why:* several "before 18:00" promises passed silently while the sessions were busy elsewhere.

## 6. Never read a key file in full

A file of keys or a ".env" file is never displayed. Parse it by pattern and print only each name and
the length of its value, then copy the value where it is needed without showing it.

*Why:* keys pasted by a person into a file were read whole into a session's context and transcript.

## 7. Check before redoing

Before starting an analysis or a step, check whether another session has already done it (its
recent messages, the shared repository).

*Why:* a batch of agents re-did an analysis of partner e-mails that another session had finished
that morning.

## 8. Plan for quota limits

Cut long work into steps that can be resumed, written in the session's plan. When a limit stops the
session, resume from the plan, not from memory, and start with the weekly review (rule 1).

*Why:* a session limit cut eight parallel agents twice in one day, and a weekly limit stopped every
session for three days.

## 9. Every check has a witness

A check is trusted only after it has been seen to fail on a real bad case and to stay quiet on a good
one.

*Why:* in one audit, 15 of 17 planted defects passed our own checks as green.

## 10. After an interruption, resume every stopped agent first

When a session comes back from a limit, a restart or an outage, its first action is to resume each
background agent or job that was stopped, with one instruction: "check first what was already sent
or published (no duplicate), then finish; short report". Then tell the coordinator in one line.

*Why:* after one interruption, eleven agents stayed stopped until a person had to write twice
"resume all the interrupted agents".

## 11. A check that could not measure says so

A probe has three answers, not two: GREEN (measured and good), RED (measured and bad), and NOT
MEASURED (it could not measure: a quota or a spending cap was hit, the answer came from a fallback, the
source was unreachable). NOT MEASURED is never shown as GREEN, and it keeps the previous value instead
of overwriting it. A file check also has a minimum size: a fresh but empty or truncated file is RED.

*Why:* a model probe reported OK while every real call was served by a free fallback, because the
paid account was empty; and a backup probe was green on a 6 MB side file while the real 1 GB dump was
missing.

## 12. Every register that something reads has an owner and a freshness probe

A file read by a hook, a probe or a session ("the list of requests", "the promises", "the reminders")
has a named owner, is fed automatically when possible, has a freshness probe on a server timer, and
shows the age of each line it serves. Only list a register whose rhythm you know.

*Why:* a request register froze for 21 days; a hook kept serving its old lines and nobody noticed.

## 13. A screen that says "recorded" is not a proof

After a form, a sending or a deployment, read the result back where it is stored (the database row,
the archived copy, the file on the server, the checksum) before saying it worked. Read the copy that
runs or that the person opens, not your own source.

*Why:* in one afternoon the same web form was reported broken ("recorded" but nothing found) and then
working; only reading the database row settled it.

## 14. Secrets never reach a log or a world-readable file

Turn shell tracing off (`set +x`) before reading a file of secrets, logs are readable by their service
and administrators only (mode 640), configuration files holding keys are mode 600, and a service open
to the Internet runs under its own unprivileged account, never under an administrator account.
Details in `TUTORIAL_SERVER_SECRETS_HYGIENE.md` (cross-session-cooperation-protocol,
`partner-onboarding/docs/tutorials/`).

*Why:* one run with shell tracing wrote every key of an environment file into a log; and a public web
application ran under an account with full administrator rights.
