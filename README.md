# Job-search agent

A repository that turns a Claude project into a job-search assistant for non-technical humans. You
talk to one chat in the Claude desktop app. It finds postings, tells you which are worth your time and
why, helps you apply, and learns what you want from how you react. It never applies or sends anything
for you.

**To use it, follow [`SETUP.md`](SETUP.md).** About 30 minutes, once. After that you only use the chat.

Template: https://github.com/kmakayee/job-search-agent

The rest of this file is for anyone who wants to know how it works, or who is setting it up for
someone else.

## How it works

Behind the chat, each piece of work runs as a cloud session that clones your copy of this repository,
follows `CLAUDE.md`, and saves back to `main`.

- **State** is files here. Every session starts from a fresh clone, so nothing depends on a
  long-lived session or on project memory. Project memory holds only how you like to be worked with.
- **Clock:** two scheduled tasks created during setup. "Job check" (default Mon, Wed, Fri) sources and
  scores, and posts only when there is a strong match or something is due. "Weekly review" always
  posts, and is where criteria and sources adapt.
- **On demand:** anything you say in the chat. Steering changes `strategy/search-criteria.md`, bumps
  its version, and triggers a bounded re-check of affected jobs.
- **Records:** one folder per posting, never moved. Status lives in the `job.md` header. Parallel
  sessions each push to main; per-job folders keep them from colliding.

## Layout

| Path | What |
|---|---|
| `CLAUDE.md` | The loop (onboard, source, evaluate, present, act, learn), the rules, how to save |
| `.claude/skills/` | Procedures: `setup`, `source`, `evaluate`, `tailor`, `review` |
| `tools/jobs.py` | Fetches employer job feeds and manages job records. Standard library only. |
| `project/instructions.md` | Text to paste into the project's instructions |
| `profile/`, `strategy/`, `jobs/`, `runs/` | Your data. Empty or defaults until setup. |

The starter `strategy/filters.json` and `strategy/target-companies.csv` are seeded for mechanical
engineering roles in Northern California. Setup rewrites both for your field and region.

## Setting it up for someone else

- Dry-run `SETUP.md` on your own Claude account with a made-up resume first.
- Sit with them for `SETUP.md`. Their copy of the repository is private to them. You see it only if
  they add you as a collaborator (an optional step in `SETUP.md`).
- To change how the assistant behaves for everyone, change this template. A copy picks the change up
  when its owner says "update the playbook" in the chat: the agent copies the playbook paths from the
  template address above and leaves `profile/`, `strategy/`, `jobs/` and `runs/` alone. If you are a
  collaborator on a copy, you can also push to it directly.
- To maintain your own variant, copy this template and change the Template line above.
- The onboarding questions appear twice: `SETUP.md` (message 2) and `.claude/skills/setup/SKILL.md`
  (step 3). Change both together.

## Checking that it is alive

`runs/` gets one file per scheduled run, including quiet ones. No new file for a week means the
schedule or the GitHub connection is broken. A scheduled task whose GitHub connection lapses skips
runs for up to 72 hours and then turns itself off.

From a clone:

```
python3 tools/jobs.py check                       # are the feeds reachable
python3 tools/jobs.py probe greenhouse waymo      # what one employer returns
python3 tools/jobs.py board                       # the pipeline
```
