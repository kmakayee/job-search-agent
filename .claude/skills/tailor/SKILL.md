---
name: tailor
description: Prepare application materials for one job - a tailored resume, a cover letter if needed, and answers to application questions - and check every claim against the user's profile. Use when the user wants to apply to a job or asks to tailor their resume.
---

# Tailor

The output is documents the user reviews and submits themselves. The risk to guard against is a resume
that says something untrue, which can cost them the job at the interview or after it.

## Draft

Read the job's `posting.md`, then `profile/resume.md` and `profile/about.md`.

- Tailoring means choosing, ordering and rewording what is already true: lead with the experience
  this posting cares about, use the posting's terms where they describe what the user really did, cut
  what is irrelevant.
- Never add a tool, skill, metric, title, date, degree or responsibility that is not in the profile.
- When the posting requires something the profile doesn't show, ask before drafting around it: "This
  one asks for experience managing a budget. Have you done that? If so, where?" If the user confirms,
  add the fact to `profile/resume.md` first, then use it. If not, leave it out and note the gap in
  your summary.
- Keep the resume to the length of the original. If the original is a Word file in the project's
  files, edit a copy of it so the layout survives. Otherwise produce a clean single-column Word file.
- Write a cover letter only if the posting asks for one or the user wants one. Half a page, specific
  to this employer, no claims beyond the resume.
- If the application has questions, draft answers in `answers.md`.

Save everything under `jobs/<id>/materials/`.

## Check

Before the user sees anything, have the draft checked by a reader who has not seen your reasoning.
Start a subagent and give it only `profile/resume.md`, `profile/about.md` and the draft, with one job:
list every statement in the draft that those two files do not support. If you cannot start a
subagent, reread the draft line by line against the profile yourself.

Fix every item it finds and check again until the list is empty. Add a log line to the job:
`<date> materials checked against profile, no unsupported claims`.

## Hand over

Give the user the files and a summary of at most five lines: what you led with and why, what you cut,
any requirement they don't meet, and anything to verify before submitting. Then:

```
python3 tools/jobs.py set <id> status=applying next_action="Review the resume and apply" next_action_date=<in two days>
```

When the user says they have applied:

```
python3 tools/jobs.py set <id> status=applied applied_on=<today> next_action="Follow up if no reply" next_action_date=<in seven days>
```
