"""Weekly Telegram reminder of SC4025 deadlines.

Reads tasks.json, sorts tasks into sections relative to today (Singapore time),
and posts one message to the group chat via the Telegram Bot API.

Environment variables (only needed when actually sending):
  TELEGRAM_BOT_TOKEN  the bot token from @BotFather (secret)
  TELEGRAM_CHAT_ID    the group chat's ID
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

# Singapore has no daylight saving, so a fixed +8 offset is exact.
SGT = timezone(timedelta(hours=8))
WINDOW_DAYS = 7
EVERYONE = "Everyone"
TASKS_FILE = Path(__file__).with_name("tasks.json")


def load_tasks(path=TASKS_FILE):
    with open(path, encoding="utf-8") as f:
        tasks = json.load(f)
    for t in tasks:
        t["start"] = date.fromisoformat(t["start"])
        t["end"] = date.fromisoformat(t["end"])
    return tasks


def today_sgt():
    return datetime.now(SGT).date()


def classify(tasks, today):
    """Sort tasks into the four message sections.

    Deadline passed:    ended in the 7 days before today
    Due this week:      ends today or within the next 6 days
    Starting this week: starts in that window but is due after it
    In progress:        started before today, due after the window
    """
    week_end = today + timedelta(days=WINDOW_DAYS - 1)
    sections = {"passed": [], "due": [], "starting": [], "in_progress": []}
    for t in tasks:
        start, end = t["start"], t["end"]
        if today - timedelta(days=WINDOW_DAYS) <= end < today:
            sections["passed"].append(t)
        elif today <= end <= week_end:
            sections["due"].append(t)
        elif today <= start <= week_end:
            sections["starting"].append(t)
        elif start < today and end > week_end:
            sections["in_progress"].append(t)
    for items in sections.values():
        items.sort(key=lambda t: (t["end"], t["start"], t["task"]))
    return sections


def fmt_day(d):
    return f"{d:%a} {d.day} {d:%b}"


def owners_text(t):
    return EVERYONE if EVERYONE in t["owners"] else ", ".join(t["owners"])


def format_message(sections, today):
    lines = [f"SC4025 deadlines: week of {fmt_day(today)}"]
    blocks = [
        ("Deadline passed (last 7 days)", "passed", lambda t: f"ended {fmt_day(t['end'])}"),
        ("Due this week", "due", lambda t: f"due {fmt_day(t['end'])}"),
        ("Starting this week", "starting", lambda t: f"starts {fmt_day(t['start'])}, due {fmt_day(t['end'])}"),
        ("In progress", "in_progress", lambda t: f"due {fmt_day(t['end'])}"),
    ]
    any_items = False
    for title, key, when in blocks:
        items = sections[key]
        if not items:
            continue
        any_items = True
        lines.append("")
        lines.append(title)
        for t in items:
            extra = f"; {t['note']}" if t.get("note") else ""
            lines.append(f"• {t['task']}: {owners_text(t)} ({when(t)}{extra})")
    if not any_items:
        lines.append("")
        lines.append("Nothing due, starting or passed this week.")
    return "\n".join(lines)


def send(text, token, chat_id):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    body = json.dumps({"chat_id": chat_id, "text": text}).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            result = json.load(resp)
    except urllib.error.HTTPError as e:
        # Report Telegram's reason without echoing the URL, which contains the token.
        try:
            detail = json.load(e).get("description", "")
        except Exception:
            detail = ""
        raise RuntimeError(f"Telegram rejected the message (HTTP {e.code}): {detail}") from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"Could not reach Telegram: {e.reason}") from None
    if not result.get("ok"):
        raise RuntimeError(f"Telegram rejected the message: {result.get('description', '')}")


def main(argv=None):
    p = argparse.ArgumentParser(description="Post this week's SC4025 deadlines to Telegram.")
    p.add_argument("--dry-run", action="store_true", help="print the message instead of sending it")
    p.add_argument("--date", type=date.fromisoformat, help="pretend today is YYYY-MM-DD (for testing)")
    p.add_argument("--tasks", type=Path, default=TASKS_FILE, help="path to tasks.json")
    args = p.parse_args(argv)

    today = args.date or today_sgt()
    message = format_message(classify(load_tasks(args.tasks), today), today)

    if args.dry_run:
        print(message)
        return 0

    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        print("Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID, or use --dry-run.", file=sys.stderr)
        return 2
    try:
        send(message, token, chat_id)
    except RuntimeError as e:
        print(e, file=sys.stderr)
        return 1
    print(f"Sent the reminder for the week of {fmt_day(today)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
