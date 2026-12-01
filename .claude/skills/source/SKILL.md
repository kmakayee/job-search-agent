---
name: source
description: Find new job postings and record them. Use for the scheduled check, when the user asks what's new, when they paste or forward a job link, and when job-alert emails need reading.
---

# Source

The goal is that every posting worth judging has a folder under `jobs/` with the posting text saved,
because postings disappear.

## Employer feeds

```
python3 tools/jobs.py sweep
```

It fetches each employer in `strategy/target-companies.csv` that has a readable feed, applies
`strategy/filters.json`, creates a folder for each new posting that passes, and marks postings that
have left their feed. Read its JSON:

- `new`: ids to evaluate.
- `held_back_for_next_sweep`: more passed than the cap. They come back next time. If this stays above
  zero for a week, the filters are too loose.
- `gone`: postings that closed. If the user shortlisted or applied to one, they need to know.
- `errors`: one employer failing is normal and needs no mention. The same employer failing in three
  runs in a row means its token changed: probe for the new one, or set its `ats` to `alerts`. Every
  employer failing means the network is blocked: say so and give the fix from `jobs.py check`.

## Job-alert emails

Only if you have a tool that searches the user's mail. Search for alert emails received since the last
check (the newest `<date>-check.md` in `runs/` has the date; on the first run, the last seven days).
For each posting in them:

```
python3 tools/jobs.py add --source email-alert --employer "..." --title "..." --location "..." --url "..."
```

A duplicate is refused and the existing id is printed, which is expected: the same job often arrives
from a feed and an alert. Do not open LinkedIn, Indeed or governmentjobs.com links. Look for the job on
the employer's own careers site, and if you find it, save its text to a file outside the repository
(under `/tmp/`) and pass `--text-file` and that page's link.
If you can't find it, record it with the alert's link and say in the Fit section that the full
posting hasn't been read.

Also search for replies from employers the user has applied to. Update the job's status and log, and
tell them.

## A link the user gives you

Fetch the page, save its text to a file under `/tmp/`, and record it with `--source pasted
--text-file`. If the link is to LinkedIn, Indeed or governmentjobs.com, ask for the posting's text to
be pasted instead. Evaluate it straight away and answer with the fit. This is a direct question, so
always answer, whatever the fit.

## After sourcing

1. Evaluate every unscored job: `python3 tools/jobs.py list --unscored`, then the `evaluate` skill.
2. On a scheduled check, write `runs/<date>-check.md`.
3. Commit and push.
4. Present as `CLAUDE.md` describes.
