---
name: evaluate
description: Score a job posting against the user's profile and search criteria and write down why. Use for new postings from a sweep, a posting the user pasted, and re-checking jobs after the criteria change.
---

# Evaluate

Read `strategy/search-criteria.md`, `profile/resume.md` and `profile/about.md` once. Then for each job
read `jobs/<id>/posting.md`. The title, location and first screen settle most `no`s; read the whole
posting only when it could be `strong` or `maybe`.

## The three fits

| Fit | Means | Then |
|---|---|---|
| `no` | Breaks a hard limit, or is plainly a different job or level | `jobs.py set <id> fit=no status=closed closed_reason=not-a-fit` |
| `maybe` | Passes every hard limit, but has one real gap or unknown: a level stretch, a new industry, pay not listed and probably low, a location at the edge | `jobs.py set <id> fit=maybe` |
| `strong` | Passes every hard limit, matches the titles and level the user wants, and their resume shows most of what the posting requires | `jobs.py set <id> fit=strong` |

Always set `criteria_version` to the version you scored against.

Be honest in both directions. A `strong` the user would never get wastes their evening; a `no` they
would have loved is a miss they never see. When unsure between two, pick the lower one and say what
would raise it.

## What to write

Replace the Fit section of `job.md` with three short parts:

- **Why it fits:** two or three points, each tied to a specific fact in the resume.
- **Gaps and unknowns:** at most two. Name requirements the resume doesn't show.
- **Check before applying:** work authorization, citizenship, clearance or license requirements; pay
  if listed; anything odd, including a posting more than 60 days old.

For a `no`, one line with the reason is enough.

## After the criteria change

Don't rescore everything. Work out what kind of change it was, then:

1. `python3 tools/jobs.py refilter` lists undecided jobs that now fail the filters. Close those as
   `not-a-fit` with a log line naming the change.
2. If the criteria got **tighter**, rescore jobs with status `new` or `shortlisted` that the change
   could affect.
3. If the criteria got **looser**, rescore jobs closed as `not-a-fit` in the last 30 days whose posting
   is still open and whose reason matches what changed. Reopen any that now fit:
   `jobs.py set <id> fit=<fit> status=new closed_reason=`. Postings the old filters removed before
   they were recorded come back on their own at the next sweep.
4. Never rescore or close a job the user has applied to or is interviewing for.
5. Cap a pass at 25 jobs, most recent first. Say how many moved and in which direction.
