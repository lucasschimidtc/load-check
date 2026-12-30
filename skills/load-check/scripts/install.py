#!/usr/bin/env python3
"""Copy the skill to ~/.claude/skills and register its hooks in ~/.claude/settings.json.
Safe to run again. Use --uninstall to remove the hooks. Not needed for the plugin install."""
import json
import os
import shutil
import sys

SRC = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
CLAUDE = os.path.expanduser("~/.claude")
DEST = os.path.join(CLAUDE, "skills", "load-check")
SETTINGS = os.path.join(CLAUDE, "settings.json")
MARK = "load-check/scripts/load_check.py"
CMD = 'python3 "$HOME/.claude/skills/' + MARK + '" --hook '


def main():
    uninstall = "--uninstall" in sys.argv
    cfg = {}
    if os.path.exists(SETTINGS):
        with open(SETTINGS, encoding="utf-8") as f:
            try:
                cfg = json.load(f)
            except ValueError as e:
                sys.exit(f"{SETTINGS} is not valid JSON ({e}). Nothing was changed.")
        shutil.copy2(SETTINGS, SETTINGS + ".bak-load-check")

    if not uninstall and os.path.realpath(DEST) != SRC:
        shutil.copytree(SRC, DEST, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", ".git"))

    hooks = cfg.setdefault("hooks", {})
    for event in ("SessionStart", "UserPromptSubmit"):
        kept = []
        for g in hooks.get(event, []):
            others = [h for h in g.get("hooks", []) if MARK not in h.get("command", "")]
            if others:
                kept.append({**g, "hooks": others})
        hooks[event] = kept
    if not uninstall:
        hooks["SessionStart"].append({"matcher": "startup|resume|clear", "hooks": [
            {"type": "command", "command": CMD + "session", "timeout": 10}]})
        hooks["UserPromptSubmit"].append({"hooks": [
            {"type": "command", "command": CMD + "prompt", "timeout": 10}]})
    for event in [k for k, v in hooks.items() if not v]:
        del hooks[event]
    if not hooks:
        del cfg["hooks"]

    os.makedirs(CLAUDE, exist_ok=True)
    with open(SETTINGS, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print("Hooks removed." if uninstall else "Installed. Open a new Claude Code session to see the table.")


main()
