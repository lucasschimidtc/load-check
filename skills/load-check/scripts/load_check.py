#!/usr/bin/env python3
"""CPU and RAM usage per app (macOS). No external dependencies.

  load_check.py [--top N]       print the table
  load_check.py --hook session  JSON for the SessionStart hook (always shows)
  load_check.py --hook prompt   JSON for the UserPromptSubmit hook (only if an app is heavy)

Environment variables:
  LOAD_CHECK_CPU       default 80, % of one core
  LOAD_CHECK_RAM       default 25, % of total RAM
  LOAD_CHECK_COOLDOWN  default 600, seconds before warning about the same app again
  LOAD_CHECK_LANG      en or pt; defaults to the system language
"""
import argparse
import json
import os
import re
import subprocess
import time

CPU_LIMIT = float(os.environ.get("LOAD_CHECK_CPU", 80))
RAM_LIMIT = float(os.environ.get("LOAD_CHECK_RAM", 25))
COOLDOWN = float(os.environ.get("LOAD_CHECK_COOLDOWN", 600))
STATE = os.path.expanduser("~/.cache/load-check.json")
LANG = os.environ.get("LOAD_CHECK_LANG") or os.environ.get("LC_ALL") or os.environ.get("LANG") or "en"
PT = LANG.lower().startswith("pt")
SYSTEM = ("/System/", "/usr/libexec/", "/usr/sbin/", "/sbin/")


def run(*cmd):
    env = {k: v for k, v in os.environ.items() if k != "LC_ALL"}
    env["LC_NUMERIC"] = "C"
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          env=env, timeout=5).stdout.decode("utf-8", "replace")


def app_name(path):
    if "com.apple.WebKit" in path:
        return "Safari e abas (WebKit)" if PT else "Safari and tabs (WebKit)"
    m = re.search(r"/([^/]+)\.app/", path)  # outermost .app, so helpers are grouped
    if m:
        return m.group(1)
    name = os.path.basename(path) or path
    if path.startswith(SYSTEM) or name == "kernel_task":
        name += " (sistema)" if PT else " (system)"
    return name


def group(ps_text):
    apps = {}
    for line in ps_text.splitlines():
        parts = line.split(None, 3)
        if len(parts) < 4:
            continue
        pid, cpu, rss, path = parts
        a = apps.setdefault(app_name(path.strip()), {"cpu": 0.0, "ram": 0, "pid": pid, "top": -1.0})
        cpu = float(cpu.replace(",", "."))
        a["cpu"] += cpu
        a["ram"] += int(rss) * 1024
        if cpu > a["top"]:
            a["pid"], a["top"] = pid, cpu
    return apps


def used_ram(vm_text):
    """Approximates Activity Monitor's 'Memory Used'."""
    page = int(re.search(r"page size of (\d+)", vm_text).group(1))

    def pages(label):
        m = re.search(re.escape(label) + r":\s+(\d+)", vm_text)
        return int(m.group(1)) if m else 0

    return page * max(0, pages("Anonymous pages") - pages("Pages purgeable")
                      + pages("Pages wired down") + pages("Pages occupied by compressor"))


def is_heavy(a, total):
    return a["cpu"] >= CPU_LIMIT or a["ram"] >= total * RAM_LIMIT / 100


def gb(n):
    return f"{n / 1024 ** 3:.1f} GB"


def table(apps, total, used, cores, top):
    # heavy apps first, then whoever is closest to a limit
    def score(item):
        a = item[1]
        return is_heavy(a, total), max(a["cpu"] / CPU_LIMIT, a["ram"] / (total * RAM_LIMIT / 100))

    rows = [("", "App", "CPU", "RAM", "PID")]
    for name, a in sorted(apps.items(), key=score, reverse=True)[:top]:
        short = name if len(name) <= 30 else name[:29] + "…"
        rows.append(("!" if is_heavy(a, total) else "", short, f"{a['cpu']:.0f}%", gb(a["ram"]), a["pid"]))
    w = [max(len(r[i]) for r in rows) for i in range(5)]

    def rule(l, m, r):
        return l + m.join("─" * (x + 2) for x in w) + r

    def fmt(r):
        cells = [r[i].ljust(w[i]) if i < 2 else r[i].rjust(w[i]) for i in range(5)]
        return "│ " + " │ ".join(cells) + " │"

    cpu = sum(a["cpu"] for a in apps.values()) / cores
    head = f"CPU {min(cpu, 100):.0f}% · RAM {gb(used)} {'de' if PT else 'of'} {gb(total)} ({used / total * 100:.0f}%)"
    return "\n".join([head, rule("┌", "┬", "┐"), fmt(rows[0]), rule("├", "┼", "┤"),
                      *map(fmt, rows[1:]), rule("└", "┴", "┘")])


def recently_alerted(heavy, always):
    """Record warnings; return True if every heavy app was already reported recently."""
    now = time.time()
    try:
        with open(STATE) as f:
            seen = {k: t for k, t in json.load(f).items() if now - t < COOLDOWN}
    except (OSError, ValueError, AttributeError, TypeError):
        seen = {}
    if not always and all(n in seen for n in heavy):
        return True
    seen.update({n: now for n in heavy})
    try:
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        with open(STATE, "w") as f:
            json.dump(seen, f)
    except OSError:
        pass
    return False


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--hook", choices=["session", "prompt"])
    p.add_argument("--top", type=int, default=6)
    args = p.parse_args()

    apps = group(run("ps", "-axo", "pid=,pcpu=,rss=,comm="))
    total = int(run("sysctl", "-n", "hw.memsize"))
    heavy = [n for n, a in apps.items() if is_heavy(a, total)]
    if args.hook and recently_alerted(heavy, args.hook == "session"):
        return
    out = table(apps, total, used_ram(run("vm_stat")), os.cpu_count() or 1, args.top)
    if heavy:
        # plugin skills are namespaced: /load-check:load-check
        cmd = "/load-check:load-check" if os.environ.get("CLAUDE_PLUGIN_ROOT") else "/load-check"
        label, close = ("Pesando agora", "Para fechar") if PT else ("Heavy right now", "To close it")
        out += f"\n{label}: {', '.join(heavy)}. {close}: {cmd}"
    print(json.dumps({"systemMessage": "\n" + out}, ensure_ascii=False) if args.hook else out)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # a warning hook must never get in the way of the session
        import sys
        if "--hook" not in sys.argv:
            sys.exit(f"load-check: {e}")
