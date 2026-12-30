---
name: load-check
description: Shows CPU and RAM usage per app on macOS and helps close whatever is slowing the machine down. Use when the user asks what is using the CPU or memory, says the Mac is slow, hot or freezing, or wants to close a heavy app.
---

# load-check

Reply in the user's language.

1. Run `python3 "${CLAUDE_SKILL_DIR}/scripts/load_check.py" --top 12` and show the whole table in your reply.
2. Say in one sentence what is heavy. If nothing is marked `!`, say everything looks normal and stop.
3. Ask what to close. Never end anything until the user has confirmed that app by name in this conversation.

## Closing

- App with a window: `osascript -e 'quit app "Name"'`. It may ask to save files, which is what we want.
- Background agent: `kill PID` (SIGTERM). First run `ps -p PID -o pid,comm` to check the PID still belongs to that app. Use `kill -9` only after a second confirmation that warns about losing unsaved work.
- Never end items marked `(system)`, or the terminal or Claude process running this session.
- Wait 5 seconds and run the script again. If the process came back, launchd is probably restarting it: explain that, and suggest restarting or updating the app, or removing it from Login Items in System Settings. Do not delete plists.

## Reading the numbers

- CPU: 100% is one full core, as in Activity Monitor. It is a recent average, so a spike that just ended may still show.
- RAM adds up an app's processes and counts shared memory more than once. Good for comparing apps, not for adding them up.
