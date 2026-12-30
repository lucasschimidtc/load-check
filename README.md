# load-check

**See what is eating your Mac before Claude Code starts working.**

A mouse driver stuck at 140% CPU can slow down your machine for hours before you notice. load-check shows CPU and RAM per app at the start of every Claude Code session, and helps you close whatever is heavy.

```
CPU 93% · RAM 9.8 GB of 16.0 GB (61%)
┌───┬──────────────────────────┬──────┬────────┬──────┐
│   │ App                      │  CPU │    RAM │  PID │
├───┼──────────────────────────┼──────┼────────┼──────┤
│ ! │ logioptionsplus_agent    │ 142% │ 0.9 GB │  812 │
│   │ Safari and tabs (WebKit) │   8% │ 1.7 GB │  951 │
│   │ Claude                   │   8% │ 1.5 GB │  901 │
└───┴──────────────────────────┴──────┴────────┴──────┘
Heavy right now: logioptionsplus_agent. To close it: /load-check
```

<sub>Sample data.</sub>

## When it shows up

| Moment | What you see |
|---|---|
| New session, resume or `/clear` | The table, always |
| Each message you send | The table, only if an app is heavy. The same app is not repeated for 10 minutes |
| `/load-check` | A longer table, and help closing an app |

## Install

As a Claude Code plugin, which sets up the hooks for you:

```bash
claude plugin marketplace add lucasschimidtc/load-check
claude plugin install load-check@load-check
```

Installed this way, the command is `/load-check:load-check`.

Or as a plain skill, with the short `/load-check` command:

```bash
git clone https://github.com/lucasschimidtc/load-check
python3 load-check/skills/load-check/scripts/install.py
```

The installer copies the skill to `~/.claude/skills` and adds two hooks to `~/.claude/settings.json`. It keeps your existing hooks and saves a backup next to the file. To remove the hooks, run it again with `--uninstall`.

Pick one of the two. With both, the table shows twice.

## Settings

Environment variables, all optional:

| Variable | Default | Meaning |
|---|---|---|
| `LOAD_CHECK_CPU` | `80` | An app is heavy above this % of one core |
| `LOAD_CHECK_RAM` | `25` | An app is heavy above this % of total RAM |
| `LOAD_CHECK_COOLDOWN` | `600` | Seconds before warning about the same app again |
| `LOAD_CHECK_LANG` | system | `en` or `pt` |

## Good to know

- **It does not close anything on its own.** The hooks only read. The skill tells Claude to ask before ending an app, but that is an instruction, not a lock.
- **Nothing is sent by the script.** It reads `ps`, `vm_stat` and `sysctl` and makes no network calls. When you run `/load-check`, Claude sees the table, including app names.
- 100% CPU is one full core, as in Activity Monitor.
- RAM per app counts shared memory more than once. Use it to compare apps, not to add them up.

## Requirements

macOS and Python 3. No packages to install.

## Status

Early. Tested on one Mac so far. Issues and reports are welcome.

## License

[MIT](LICENSE)
