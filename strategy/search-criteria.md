---
version: 0
updated:
---

# Search criteria

Version 0 means onboarding has not happened. Follow the `setup` skill.

The starter `filters.json` and `target-companies.csv` are seeded for mechanical engineering roles in
Northern California. Setup rewrites both for the user's field and region.

`filters.json` is derived from this file. Whenever this file changes, rewrite `filters.json` to match,
and keep it loose: it only removes postings that are obviously wrong, and scoring does the rest.

## Hard limits

A posting that breaks one of these is never shown.

- Where:
- Pay floor:
- Dealbreakers:
- Eligibility (from `profile/about.md`):

## Wants

Used to rank what passes the hard limits.

- Titles and level:
- Industries:
- Dream companies:
- More like these (jobs the user liked, and what they liked):
- Less like these:

## How often to get in touch

- Checks:
- Weekly review:

## Change log

One line per change: date, new version, what changed, in the user's words where possible.
