#!/usr/bin/env python3
"""Job records tool for the job-search agent. Python standard library only.

Run from anywhere:  python3 tools/jobs.py <command>

  check                     Can this machine reach the job feeds? Run this first in setup.
  probe ATS TOKEN [--brief] Show what one employer's feed returns. Use before adding an employer.
  sweep [--max-new N]       Fetch every feed in strategy/target-companies.csv. Create a folder under
                            jobs/ for each new posting that passes strategy/filters.json. Mark
                            postings that have disappeared from their feed.
  add --employer E --title T --url U [--location L] [--source S] [--posted D] [--text-file F]
                            Record a posting found another way (email alert, pasted link, search).
                            Refuses duplicates and prints the existing id.
  set ID key=value ...      Change header fields of a job (status, fit, next_action_date, ...).
  list [--status S] [--fit F] [--unscored] [--unshown] [--due]
                            List jobs as JSON.
  refilter                  List undecided jobs that fail the current filters (after a strategy change).
  board                     Print the pipeline as a markdown table.

Everything prints JSON except `board`. Feeds supported: greenhouse, lever, ashby, smartrecruiters.
Rows in target-companies.csv with any other `ats` value are skipped and reported as not_fetched.
"""

import argparse
import csv
import datetime as dt
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JOBS = ROOT / "jobs"
COMPANIES = ROOT / "strategy" / "target-companies.csv"
FILTERS = ROOT / "strategy" / "filters.json"

USER_AGENT = "job-search-agent/1.0 (personal job search, low request rate)"
SUPPORTED = ("greenhouse", "lever", "ashby", "smartrecruiters")
FEED_HOSTS = {
    "greenhouse": "boards-api.greenhouse.io",
    "lever": "api.lever.co",
    "ashby": "api.ashbyhq.com",
    "smartrecruiters": "api.smartrecruiters.com",
}

STATUSES = ("new", "shortlisted", "applying", "applied", "interviewing", "offer", "closed")
FITS = ("", "strong", "maybe", "no")
CLOSED_REASONS = ("", "not-a-fit", "passed", "expired", "rejected", "withdrawn", "accepted")
PASS_TAGS = ("", "commute", "pay", "seniority", "industry", "role-type", "company", "other")
FIELDS = (
    "id", "employer", "title", "location", "url", "source", "board", "ats_id", "posted", "found",
    "status", "fit", "shown", "applied_on", "criteria_version", "next_action", "next_action_date",
    "closed_reason", "pass_tag", "posting_open", "gone_on",
)
ENUMS = {"status": STATUSES, "fit": FITS, "closed_reason": CLOSED_REASONS, "pass_tag": PASS_TAGS}
DATE_FIELDS = ("posted", "found", "shown", "applied_on", "next_action_date", "gone_on")


def today():
    return dt.date.today().isoformat()


def out(obj):
    print(json.dumps(obj, indent=2, ensure_ascii=False))


def fail(message):
    out({"error": message})
    sys.exit(1)


# ---------- fetching ----------

class FetchError(Exception):
    pass


def http_get(url):
    """GET a URL and return text. Falls back to curl, which follows the machine's proxy setup."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            return response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise FetchError("404 not found (wrong token, or the employer moved to another job system)")
        first_error = "HTTP %s" % error.code
    except Exception as error:  # DNS failure, blocked host, TLS problem
        first_error = "%s: %s" % (type(error).__name__, error)
    if shutil.which("curl"):
        result = subprocess.run(
            ["curl", "-sS", "-L", "--fail", "--max-time", "40", "-A", USER_AGENT, url],
            capture_output=True, text=True,
        )
        if result.returncode == 0 and result.stdout:
            return result.stdout
        raise FetchError("%s; curl: %s" % (first_error, result.stderr.strip()[:200] or "exit %s" % result.returncode))
    raise FetchError(first_error)


def get_json(url):
    text = http_get(url)
    try:
        return json.loads(text)
    except ValueError:
        raise FetchError("response was not JSON (the host may be blocked by the network settings)")


class _Text(HTMLParser):
    BLOCK = {"p", "div", "br", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "tr", "section"}

    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "li":
            self.parts.append("\n- ")
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.BLOCK or tag == "li":
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)


def to_text(markup):
    if not markup:
        return ""
    parser = _Text()
    parser.feed(markup)
    parser.close()
    text = "".join(parser.parts).replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def day(value):
    """Normalise an ISO timestamp or epoch milliseconds to YYYY-MM-DD ('' if unknown)."""
    if not value:
        return ""
    if isinstance(value, (int, float)):
        return dt.datetime.fromtimestamp(value / 1000, dt.timezone.utc).date().isoformat()
    match = re.match(r"\d{4}-\d{2}-\d{2}", str(value))
    return match.group(0) if match else ""


def fetch_greenhouse(token):
    data = get_json("https://boards-api.greenhouse.io/v1/boards/%s/jobs?content=true" % token)
    for job in data.get("jobs", []):
        yield {
            "ats_id": str(job.get("id")),
            "title": (job.get("title") or "").strip(),
            "location": ((job.get("location") or {}).get("name") or "").strip(),
            "url": job.get("absolute_url") or "",
            "posted": day(job.get("first_published") or job.get("updated_at")),
            "text": to_text(html.unescape(job.get("content") or "")),  # Greenhouse escapes its HTML
        }


def fetch_lever(token):
    data = get_json("https://api.lever.co/v0/postings/%s?mode=json" % token)
    if not isinstance(data, list):
        raise FetchError("unexpected response from Lever")
    for job in data:
        categories = job.get("categories") or {}
        locations = categories.get("allLocations") or [categories.get("location") or ""]
        sections = [job.get("descriptionPlain") or to_text(job.get("description"))]
        for block in job.get("lists") or []:
            sections.append("%s\n%s" % (block.get("text", ""), to_text(block.get("content"))))
        sections.append(job.get("additionalPlain") or to_text(job.get("additional")))
        yield {
            "ats_id": str(job.get("id")),
            "title": (job.get("text") or "").strip(),
            "location": "; ".join(x for x in locations if x),
            "url": job.get("hostedUrl") or "",
            "posted": day(job.get("createdAt")),
            "text": "\n\n".join(s.strip() for s in sections if s and s.strip()),
        }


def fetch_ashby(token):
    data = get_json("https://api.ashbyhq.com/posting-api/job-board/%s" % token)
    for job in data.get("jobs", []):
        if job.get("isListed") is False:
            continue
        locations = [job.get("location") or ""]
        locations += [(x or {}).get("location") or "" for x in job.get("secondaryLocations") or []]
        yield {
            "ats_id": str(job.get("id")),
            "title": (job.get("title") or "").strip(),
            "location": "; ".join(x for x in locations if x),
            "url": job.get("jobUrl") or "",
            "posted": day(job.get("publishedAt")),
            "text": job.get("descriptionPlain") or to_text(job.get("descriptionHtml")),
        }


def fetch_smartrecruiters(token):
    offset = 0
    while True:
        page = get_json(
            "https://api.smartrecruiters.com/v1/companies/%s/postings?limit=100&offset=%d" % (token, offset)
        )
        content = page.get("content") or []
        for job in content:
            place = job.get("location") or {}
            parts = [place.get("city"), place.get("region"), place.get("country")]
            yield {
                "ats_id": str(job.get("id")),
                "title": (job.get("name") or "").strip(),
                "location": ", ".join(x for x in parts if x) + (" (remote)" if place.get("remote") else ""),
                "url": "https://jobs.smartrecruiters.com/%s/%s" % (token, job.get("id")),
                "posted": day(job.get("releasedDate")),
                "text": "",
                "detail_url": "https://api.smartrecruiters.com/v1/companies/%s/postings/%s" % (token, job.get("id")),
            }
        offset += len(content)
        if not content or offset >= int(page.get("totalFound") or 0) or offset >= 2000:
            break
        time.sleep(0.3)


def fill_text(posting):
    """SmartRecruiters lists carry no description; fetch it only for postings we keep."""
    if posting.get("text") or not posting.get("detail_url"):
        return
    try:
        detail = get_json(posting["detail_url"])
    except FetchError:
        return
    sections = ((detail.get("jobAd") or {}).get("sections") or {})
    chunks = []
    for key in ("jobDescription", "qualifications", "additionalInformation"):
        block = sections.get(key) or {}
        if block.get("text"):
            chunks.append("%s\n%s" % (block.get("title") or key, to_text(block["text"])))
    posting["text"] = "\n\n".join(chunks)


FETCHERS = {
    "greenhouse": fetch_greenhouse,
    "lever": fetch_lever,
    "ashby": fetch_ashby,
    "smartrecruiters": fetch_smartrecruiters,
}


# ---------- filters ----------

def load_filters():
    if not FILTERS.exists():
        return {}
    try:
        return json.loads(FILTERS.read_text())
    except ValueError as error:
        fail("strategy/filters.json is not valid JSON: %s" % error)


def whole(phrase, text):
    return re.search(r"(?<![a-z0-9])%s(?![a-z0-9])" % re.escape(phrase.lower()), text) is not None


def passes(filters, title, location):
    """Return (True, '') or (False, reason). Deliberately loose: it only removes obvious misses."""
    title_l, location_l = title.lower(), location.lower()
    wanted = [x.lower() for x in filters.get("title_any", [])]
    if wanted and not any(x in title_l for x in wanted):
        return False, "title has none of the wanted words"
    for word in filters.get("title_none", []):
        if whole(word, title_l):
            return False, "title contains '%s'" % word
    places = [x.lower() for x in filters.get("location_any", [])]
    if places:
        if not location_l.strip():
            if not filters.get("keep_unknown_location", True):
                return False, "no location given"
        elif not any(whole(x, location_l) for x in places):
            return False, "location not in the wanted list"
    return True, ""


# ---------- job records ----------

def slug(text, limit=48):
    value = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return value[:limit].strip("-") or "x"


def norm(text):
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


GENERIC_PLACES = {"us", "usa", "united states", "uk", "united kingdom", "canada", "remote", "hybrid", "onsite"}


def dedup_key(employer, title, location):
    # Compare on the first place named, so "Oakland, CA" and "Oakland, California" are one job.
    # If that part is only a country, a state code or "Remote", compare the whole location instead.
    first_place = norm(re.split(r"[;,/|]", location or "")[0])
    if first_place in GENERIC_PLACES or len(first_place) <= 2:
        first_place = norm(location)
    return "%s|%s|%s" % (norm(employer), norm(title), first_place)


def encode(value):
    value = "" if value is None else str(value)
    if value == "" or re.match(r"^[A-Za-z0-9][A-Za-z0-9 ._/()&+'-]*$", value) and ": " not in value:
        return value
    return json.dumps(value, ensure_ascii=False)


def decode(value):
    value = value.strip()
    if value.startswith('"'):
        try:
            return json.loads(value)
        except ValueError:
            return value.strip('"')
    return value


def read_job(path):
    """Return (fields, body) for a job.md. The header is flat `key: value` lines between --- lines."""
    text = path.read_text()
    fields = {}
    body = text
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            for line in text[4:end].splitlines():
                if ":" in line:
                    key, _, value = line.partition(":")
                    fields[key.strip()] = decode(value)
            body = text[end + 4:].lstrip("\n")
    return fields, body


def write_job(path, fields, body):
    keys = [k for k in FIELDS if k in fields] + [k for k in fields if k not in FIELDS]
    header = "\n".join(("%s: %s" % (k, encode(fields[k]))).rstrip() for k in keys)
    path.write_text("---\n%s\n---\n\n%s" % (header, body if body.endswith("\n") else body + "\n"))


def all_jobs():
    jobs = []
    if JOBS.exists():
        for path in sorted(JOBS.glob("*/job.md")):
            fields, _ = read_job(path)
            fields.setdefault("id", path.parent.name)
            jobs.append((path, fields))
    return jobs


def create_job(employer, posting, source, board=""):
    # Readable name plus a short hash, so ids are stable and two similar titles never share a folder.
    unique = "%s|%s" % (board, posting["ats_id"]) if posting.get("ats_id") else dedup_key(
        employer, posting["title"], posting.get("location", ""))
    base = "%s-%s-%s" % (slug(employer, 28), slug(posting["title"]), hashlib.sha1(unique.encode()).hexdigest()[:6])
    job_id, attempt = base, 1
    while (JOBS / job_id).exists():
        attempt += 1
        job_id = "%s-%d" % (base, attempt)
    folder = JOBS / job_id
    folder.mkdir(parents=True)
    fields = {
        "id": job_id, "employer": employer, "title": posting["title"],
        "location": posting.get("location", ""), "url": posting.get("url", ""),
        "source": source, "board": board, "ats_id": posting.get("ats_id", ""),
        "posted": posting.get("posted", ""), "found": today(),
        "status": "new", "fit": "", "shown": "", "applied_on": "", "criteria_version": "",
        "next_action": "", "next_action_date": "", "closed_reason": "", "pass_tag": "",
        "posting_open": "true", "gone_on": "",
    }
    body = (
        "## Fit\n\n(not scored yet)\n\n"
        "## Feedback\n\n"
        "## Log\n\n- %s found via %s\n" % (today(), source)
    )
    write_job(folder / "job.md", fields, body)
    text = posting.get("text") or "(No description was captured. Open the link.)"
    (folder / "posting.md").write_text(
        "# %s\n\n%s | %s\n\n%s\n\nCaptured %s. Posted %s.\n\n---\n\n%s\n" % (
            posting["title"], employer, posting.get("location") or "location not given",
            posting.get("url", ""), today(), posting.get("posted") or "date unknown", text,
        )
    )
    return job_id


def load_companies():
    if not COMPANIES.exists():
        fail("strategy/target-companies.csv is missing")
    with COMPANIES.open(newline="") as handle:
        rows = [
            {k: (v or "").strip() for k, v in row.items() if k}
            for row in csv.DictReader(handle)
        ]
    return [r for r in rows if r.get("employer") and not r["employer"].startswith("#")]


# ---------- commands ----------

def cmd_check(_args):
    """One small request per feed host, using the first employer listed for each."""
    companies = load_companies()
    results = {}
    for ats in SUPPORTED:
        row = next((r for r in companies if r.get("ats") == ats and r.get("token")), None)
        if not row:
            results[ats] = {"host": FEED_HOSTS[ats], "result": "not tested (no employer uses it yet)"}
            continue
        try:
            count = sum(1 for _ in FETCHERS[ats](row["token"]))
            results[ats] = {"host": FEED_HOSTS[ats], "result": "ok", "tested_with": row["employer"], "postings": count}
        except FetchError as error:
            results[ats] = {"host": FEED_HOSTS[ats], "result": "FAILED", "tested_with": row["employer"], "detail": str(error)}
    tested = [k for k, v in results.items() if v["result"] in ("ok", "FAILED")]
    failed = [k for k, v in results.items() if v["result"] == "FAILED"]
    if failed:
        advice = (
            "The cloud environment's network access is probably set to Limited. Ask the user to open "
            "the Code tab, click the environment name under the message box (Default), open its "
            "settings, and set Network access to Full (or add these hosts to Allowed domains: %s). "
            "The change reaches new sessions only." % ", ".join(FEED_HOSTS.values())
        )
    elif not tested:
        advice = "No employer in strategy/target-companies.csv has a readable feed, so the network was not tested."
    else:
        advice = ""
    out({"feeds": results, "ok": bool(tested) and not failed, "if_failed": advice})


def cmd_probe(args):
    if args.ats not in SUPPORTED:
        fail("ats must be one of: %s" % ", ".join(SUPPORTED))
    filters = load_filters()
    try:
        postings = list(FETCHERS[args.ats](args.token))
    except FetchError as error:
        if args.brief:
            print("%-16s%-26s FAILED %s" % (args.ats, args.token, str(error)[:50]))
            return
        fail(str(error))
    kept = [p for p in postings if passes(filters, p["title"], p["location"])[0]]
    if args.brief:
        sample = "; ".join("%s @ %s" % (p["title"][:40], p["location"][:24]) for p in kept[:2])
        print("%-16s%-26s postings=%-5d pass_filters=%-4d %s" % (args.ats, args.token, len(postings), len(kept), sample))
        return
    title_only = dict(filters, location_any=[])
    out({
        "ats": args.ats, "token": args.token, "postings": len(postings),
        "pass_title_filter": sum(1 for p in postings if passes(title_only, p["title"], "")[0]),
        "pass_filters": len(kept),
        "sample_kept": [{"title": p["title"], "location": p["location"], "posted": p["posted"]} for p in kept[:8]],
        "sample_locations": sorted({p["location"] for p in postings if p["location"]})[:15],
    })


def cmd_sweep(args):
    filters = load_filters()
    companies = load_companies()
    existing = all_jobs()
    seen_ids = {(f.get("board", ""), f.get("ats_id", "")) for _, f in existing}
    seen_keys = {dedup_key(f.get("employer", ""), f.get("title", ""), f.get("location", "")) for _, f in existing}

    candidates, errors, not_fetched, per_employer, gone = [], [], [], [], []
    for row in companies:
        ats, token, employer = row.get("ats", ""), row.get("token", ""), row["employer"]
        if ats not in SUPPORTED or not token:
            not_fetched.append({"employer": employer, "ats": ats or "none", "careers_url": row.get("careers_url", "")})
            continue
        board = "%s/%s" % (ats, token)
        try:
            postings = list(FETCHERS[ats](token))
        except FetchError as error:
            errors.append({"employer": employer, "board": board, "error": str(error)})
            continue
        live_ids = {p["ats_id"] for p in postings}
        kept = 0
        for posting in postings:
            if not passes(filters, posting["title"], posting["location"])[0]:
                continue
            kept += 1
            key = dedup_key(employer, posting["title"], posting["location"])
            if (board, posting["ats_id"]) in seen_ids or key in seen_keys:
                continue
            seen_keys.add(key)
            candidates.append((employer, board, ats, posting))
        per_employer.append({"employer": employer, "postings": len(postings), "pass_filters": kept})
        cut_off = ats == "smartrecruiters" and len(postings) >= 2000
        if postings and not cut_off:  # an empty or cut-off feed says nothing about what has closed
            for path, fields in existing:
                if (fields.get("board") == board and fields.get("posting_open") == "true"
                        and fields.get("ats_id") not in live_ids):
                    fields, body = read_job(path)
                    fields["posting_open"], fields["gone_on"] = "false", today()
                    write_job(path, fields, body.rstrip("\n") + "\n- %s posting no longer in the employer's feed\n" % today())
                    if fields.get("status") != "closed":  # closed jobs are marked but not reported
                        gone.append(fields.get("id", path.parent.name))
        time.sleep(0.4)

    # Newest first within each employer, then one from each employer in turn, so a single large
    # employer cannot fill the whole batch.
    by_employer = {}
    for candidate in sorted(candidates, key=lambda c: c[3].get("posted") or "", reverse=True):
        by_employer.setdefault(candidate[0], []).append(candidate)
    ordered = []
    while any(by_employer.values()):
        for queue in by_employer.values():
            if queue:
                ordered.append(queue.pop(0))
    created = []
    for employer, board, ats, posting in ordered[: args.max_new]:
        fill_text(posting)
        created.append(create_job(employer, posting, ats, board))
    out({
        "date": today(),
        "employers_fetched": len(per_employer),
        "new": created,
        "held_back_for_next_sweep": max(0, len(candidates) - args.max_new),
        "gone": gone,
        "errors": errors,
        "not_fetched": not_fetched,
        "per_employer": per_employer,
    })


def cmd_add(args):
    key = dedup_key(args.employer, args.title, args.location)
    for _, fields in all_jobs():
        same_url = args.url and fields.get("url") == args.url
        if same_url or dedup_key(fields.get("employer", ""), fields.get("title", ""), fields.get("location", "")) == key:
            out({"duplicate_of": fields["id"], "status": fields.get("status"), "fit": fields.get("fit")})
            return
    text = ""
    if args.text_file:
        text = Path(args.text_file).read_text()
    posting = {"title": args.title.strip(), "location": args.location.strip(), "url": args.url.strip(),
               "posted": day(args.posted), "text": text, "ats_id": ""}
    out({"created": create_job(args.employer.strip(), posting, args.source)})


def cmd_set(args):
    path = JOBS / args.id / "job.md"
    if not path.exists():
        fail("no such job: %s" % args.id)
    fields, body = read_job(path)
    changed = {}
    for pair in args.pairs:
        key, sep, value = pair.partition("=")
        if not sep or key not in FIELDS or key == "id":
            fail("bad field '%s'. Fields: %s" % (pair, ", ".join(f for f in FIELDS if f != "id")))
        if key in ENUMS and value not in ENUMS[key]:
            fail("%s must be one of: %s" % (key, ", ".join(x or "(empty)" for x in ENUMS[key])))
        if key in DATE_FIELDS and value and not re.match(r"^\d{4}-\d{2}-\d{2}$", value):
            fail("%s must be a date like 2026-12-08" % key)
        fields[key] = value
        changed[key] = value
    if fields.get("status") == "closed" and not fields.get("closed_reason"):
        fail("a closed job needs closed_reason: %s" % ", ".join(x for x in CLOSED_REASONS if x))
    write_job(path, fields, body)
    out({"id": args.id, "changed": changed})


def cmd_list(args):
    rows = []
    for _, f in all_jobs():
        if args.status and f.get("status") != args.status:
            continue
        if args.fit and f.get("fit") != args.fit:
            continue
        if args.unscored and (f.get("fit") or f.get("status") != "new"):
            continue
        if args.unshown and (f.get("shown") or f.get("status") != "new"):
            continue
        if args.due and not (f.get("next_action_date") and f["next_action_date"] <= today() and f.get("status") != "closed"):
            continue
        rows.append({k: f.get(k, "") for k in (
            "id", "employer", "title", "location", "status", "fit", "shown", "applied_on", "posted", "found",
            "next_action", "next_action_date", "closed_reason", "pass_tag", "posting_open", "criteria_version", "url")})
    out(rows)


def cmd_refilter(_args):
    filters = load_filters()
    failing = []
    for _, f in all_jobs():
        if f.get("status") not in ("new", "shortlisted"):
            continue
        ok, reason = passes(filters, f.get("title", ""), f.get("location", ""))
        if not ok:
            failing.append({"id": f["id"], "status": f.get("status"), "fit": f.get("fit"), "reason": reason})
    out({"fail_current_filters": failing})


def cmd_board(_args):
    jobs = [f for _, f in all_jobs()]
    order = ("offer", "interviewing", "applied", "applying", "shortlisted", "new")
    lines = []
    for status in order:
        group = [f for f in jobs if f.get("status") == status and not (status == "new" and f.get("fit") == "no")]
        if not group:
            continue
        group.sort(key=lambda f: ({"strong": 0, "maybe": 1}.get(f.get("fit"), 2), f.get("next_action_date") or "9999"))
        lines += ["", "### %s (%d)" % (status.capitalize(), len(group)), "",
                  "| Job | Employer | Where | Fit | Next step | By |", "|---|---|---|---|---|---|"]
        for f in group:
            lines.append("| [%s](%s) | %s | %s | %s | %s | %s |" % (
                f.get("title", "").replace("|", "/"), f.get("url", ""), f.get("employer", ""),
                f.get("location", "").replace("|", "/"), f.get("fit", "") or "not scored",
                f.get("next_action", ""), f.get("next_action_date", "")))
    closed = [f for f in jobs if f.get("status") == "closed"]
    if closed:
        counts = {}
        for f in closed:
            counts[f.get("closed_reason") or "unknown"] = counts.get(f.get("closed_reason") or "unknown", 0) + 1
        lines += ["", "Closed: " + ", ".join("%d %s" % (n, r) for r, n in sorted(counts.items()))]
    print("\n".join(lines).strip() or "No jobs recorded yet.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check").set_defaults(run=cmd_check)
    p = sub.add_parser("probe"); p.add_argument("ats"); p.add_argument("token")
    p.add_argument("--brief", action="store_true", help="one line of output"); p.set_defaults(run=cmd_probe)
    p = sub.add_parser("sweep"); p.add_argument("--max-new", type=int, default=40); p.set_defaults(run=cmd_sweep)
    p = sub.add_parser("add")
    p.add_argument("--employer", required=True); p.add_argument("--title", required=True)
    p.add_argument("--url", required=True); p.add_argument("--location", default="")
    p.add_argument("--source", default="pasted", choices=("pasted", "email-alert", "search"))
    p.add_argument("--posted", default=""); p.add_argument("--text-file", default="")
    p.set_defaults(run=cmd_add)
    p = sub.add_parser("set"); p.add_argument("id"); p.add_argument("pairs", nargs="+"); p.set_defaults(run=cmd_set)
    p = sub.add_parser("list")
    p.add_argument("--status", choices=STATUSES); p.add_argument("--fit", choices=[f for f in FITS if f])
    p.add_argument("--unscored", action="store_true"); p.add_argument("--unshown", action="store_true")
    p.add_argument("--due", action="store_true"); p.set_defaults(run=cmd_list)
    sub.add_parser("refilter").set_defaults(run=cmd_refilter)
    sub.add_parser("board").set_defaults(run=cmd_board)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
