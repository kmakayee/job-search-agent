---
name: review
description: The weekly review of the job search - what happened, what is due, what the user's reactions suggest changing, and whether the sources are healthy. Use for the scheduled weekly review or when the user asks how the search is going.
---

# Weekly review

This is the one message the user gets every week whether or not anything happened, and the place where
the search adapts. Read the week's files in `runs/`, then `python3 tools/jobs.py board` and
`python3 tools/jobs.py list`.

## Work through these

1. **The week in numbers.** Found, shown, shortlisted, applied, replies.
2. **What is due.** `jobs.py list --due`. Anything with `applied_on` more than 14 days ago and no
   reply: suggest a follow-up, or closing it.
3. **Worth a second look.** Up to five `maybe` jobs the user hasn't seen, best first. Mark them shown.
4. **Patterns in the user's reactions.** Count `pass_tag` values across jobs they passed on. Three or
   more of the same tag is a pattern: propose a rule as a question ("You've passed on three jobs for
   commute. Should I stop showing anything more than 30 minutes away?"). Change the criteria only
   after a yes. Look at what they said yes to as well, and add what those jobs share to "More like
   these".
5. **Sources.**
   - An employer that errored in every run this week: probe for a new token, or set it to `alerts`.
   - An employer with no posting passing the filters in four weeks: propose dropping it.
   - Discovery: one search for employers like the ones the user liked, in their regions and
     industries. Probe each with `jobs.py probe <ats> <token> --brief` and add up to five that respond.
   - If no check ran this week, say so plainly. It usually means the connection to GitHub or the
     schedule needs attention (see the troubleshooting table in `SETUP.md`).
6. **Housekeeping.** Close as `expired` any undecided job whose posting is gone, and any unseen
   `maybe` older than 30 days.
7. **Pace.** If two weeks of checks found nothing strong, propose widening the criteria or adding
   employers. If the user is busy with interviews, offer to pause the checks.

## The message

At most fifteen lines. Lead with whatever needs a decision, then the numbers in one line, what is due,
the second-look jobs at one line each (title, employer, city, main gap, link), and one or two
questions from steps 4 and 7.

On a scheduled review, write `runs/<date>-review.md`. Commit and push.
