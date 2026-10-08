# SC4025 Telegram deadline reminder

Posts this week's SC4025 deadlines and owners to the group's Telegram chat every Monday at 00:00 Singapore time.

- `tasks.json`: the master list of tasks. Edit dates and owners here; whole-team tasks use `"Everyone"`.
- `reminder.py`: reads `tasks.json`, sorts tasks into four sections, and sends one message.
- `tests/`: checks for the date rules.

## Message sections

| Section | Rule (today = the Monday it runs) |
|---|---|
| Deadline passed (last 7 days) | ended in the 7 days before today |
| Due this week | ends today or within the next 6 days |
| Starting this week | starts in that window, due after it |
| In progress | started before today, due after the window |

## Run it

Python 3.9+ with no extra packages.

```
python reminder.py --dry-run                    # print this week's message
python reminder.py --dry-run --date 2026-11-09  # preview a given Monday
python -m unittest discover tests               # run the tests
python reminder.py                              # send (needs the two variables below)
```

## Configuration

Set these as environment variables, never in a file in this repo:

- `TELEGRAM_BOT_TOKEN`: the bot token from @BotFather
- `TELEGRAM_CHAT_ID`: the group chat's ID

The cloud environment that runs the routine must allow `api.telegram.org` (Network access: Custom).
