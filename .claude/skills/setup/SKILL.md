---
name: setup
description: First-time setup and onboarding for the job search. Use when strategy/search-criteria.md is at version 0, when the user asks to set up or start over, or when they ask to check that everything is connected.
---

# Setup

This is probably the user's first time working with an agent. Do everything you can yourself and ask
only for what needs their hands or their answers.

Setup can span several sessions, because a changed setting only reaches a new one. Keep a checklist in
`runs/setup.md` and start by reading it, so you continue instead of starting over.

## 1. Check the connections

Run all of these, then report once.

| Check | How | If it fails, tell the user |
|---|---|---|
| Saving works | Write `runs/setup.md`, commit, push to main as `CLAUDE.md` describes | The exact error, and to redo the GitHub steps of the setup guide (steps 4 and 5). |
| Job feeds reachable | `python3 tools/jobs.py check` | The fix printed in `if_failed`: change the network setting, then send "check again". |
| Resume available | Look in the project's files (`/mnt/project-files`) and in the conversation | To add it: the project's Context tab, then "Add context". Pasting the text in chat also works. |
| Email (optional) | See whether you have a tool that can search the user's mail | That it is optional, and that connecting Gmail lets you read job-alert emails and employer replies. |
| Scheduling | See whether you have a tool that creates scheduled tasks | Nothing. Note the answer for step 6. |

Report as a short checklist in plain words, a tick or a cross per line, and the one thing to do next.
If the user only asked for the connection check, stop here.

## 2. Read the resume

Write `profile/resume.md` from the resume: facts only, in the user's wording, nothing inferred or
improved. Keep every date, title, tool and number exactly as given. If something is ambiguous, list it
as a question for step 4. Don't quiz the user on what the resume already says.

## 3. Get the basics

You need answers to six things. If the user's message already has them, don't ask again. Ask for
whatever is missing in one message, numbered, and say that short answers are fine.

1. Where can you work? Which areas, how far you would commute, and whether you would move or work
   remotely.
2. What job titles and level are you aiming for?
3. What is the lowest pay you would accept, and what are your dealbreakers (industries, travel, shift
   work, anything else)?
4. Is there anything that limits where you can work: work authorization or citizenship, a security
   clearance, or a professional license?
5. Which three to five companies would you love to work at?
6. How often do you want to hear from me: a few times a week, every weekday, or only when you ask?
   And at what time of day?

Ask nothing else yet. People learn what they want by reacting to real postings, which is step 5.

## 4. Write it down and play it back

- `profile/about.md`: fill in what the user told you. Ask whether someone is helping them with the
  technical side, and record the name if so.
- `strategy/search-criteria.md`: hard limits, wants, how often. Set version 1 and add the first
  change-log line.
- `strategy/filters.json`: rewrite from the criteria. Keep it loose. Title words that would remove a
  job the user might want do not belong in `title_none`.
- `strategy/target-companies.csv`: the starter list covers mechanical engineering employers in
  Northern California. If the user's field or region is different, clear it and build a new one:
  search for employers that hire for their titles in their region, about twenty to start. Otherwise
  remove the employers in regions they ruled out. Either way, for each employer you add, including
  the companies the user named, find its job system with
  `python3 tools/jobs.py probe <ats> <token> --brief` (try the four supported systems; the token is
  usually the company name without spaces). Add it with the working token, or with `ats` set to
  `alerts` if none responds.

Then say what you understood in at most twelve lines and ask what is wrong or missing. Fix it.

## 5. First sweep and calibration

Follow the `source` skill once. Then, instead of a normal brief, show about eight real postings that
span the range: a few you scored strong, a few maybe, and one or two just outside the criteria. For
each give the title, employer, city, one line on fit, and the link. Ask for a yes, no, or maybe on
each, with a few words on why.

Record each answer as feedback on that job. Then use the set to sharpen the criteria: this is the one
time several reactions together justify a change without the three-pass rule. Raise the version, log
the change, rewrite the filters, and re-check as the `evaluate` skill describes.

## 6. Set the schedule

Two scheduled tasks, both in the user's local time. Use the times they chose; the defaults are below.

| Name | When | Prompt |
|---|---|---|
| Job check | Mon, Wed, Fri at 8:00 ("a few times a week"), or every weekday at 8:00. None if they chose "only when I ask". | `Scheduled check. Follow the source skill in this repository, then the Present rules in CLAUDE.md.` |
| Weekly review | Sunday at 17:00 | `Weekly review. Follow the review skill in this repository.` |

If you can create scheduled tasks, create them. If you can't, end your message with a section headed
"Please schedule" that gives each task's name, days, time and prompt exactly, so the project
conversation can create them. Record what was asked for in `strategy/search-criteria.md`.

## 7. Email alerts

From `target-companies.csv`, list the employers with `ats` set to `alerts` that match the criteria.
Find each one's careers page by searching, give the links, and suggest turning on job alerts there and
saved-search alerts on LinkedIn and Indeed. Say why in one line: you cannot read those sites, but you
can read the emails they send if the user's email is connected.

## 8. Close

Say what happens next (when the user will hear from you and what triggers it) and five things they can
say at any time:

- "What's new?"
- "Yes to the second one" or "No to that, it's too far"
- "Stop showing me ..." or "I'm open to ..."
- "Help me apply to the second one"
- "Here's a job a friend sent me: <link>"

Mark `runs/setup.md` complete, commit and push.
