#!/usr/bin/env python3
"""
Dev runner for the Slack bot with hot reload.
Watches .py files and restarts the bot when they change.
Run with: make slack-dev  or  python run_slack_dev.py
"""

import os
import subprocess
import sys
import time

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler


PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
WATCHED_SUFFIXES = (".py",)
DEBOUNCE_SEC = 0.5


class RestartHandler(FileSystemEventHandler):
    def __init__(self, run_fn):
        self.run_fn = run_fn
        self.last_restart = 0

    def on_modified(self, event):
        if event.is_directory:
            return
        path = event.src_path
        if path.endswith(WATCHED_SUFFIXES) and os.path.isfile(path):
            if time.monotonic() - self.last_restart < DEBOUNCE_SEC:
                return
            self.last_restart = time.monotonic()
            print("\n  [dev] change detected, restarting bot…\n")
            self.run_fn(restart=True)


def main():
    env = os.environ.copy()
    env.setdefault("GENTLEMAN_SLACK_DEBUG", "1")

    process = None

    def run_bot(restart=False):
        nonlocal process
        if process is not None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
            process = None
        process = subprocess.Popen(
            [sys.executable, os.path.join(PROJECT_DIR, "slack_bot.py")],
            cwd=PROJECT_DIR,
            env=env,
            stdin=sys.stdin,
            stdout=sys.stdout,
            stderr=sys.stderr,
        )

    run_bot()
    handler = RestartHandler(run_bot)
    observer = Observer()
    observer.schedule(handler, PROJECT_DIR, recursive=False)
    observer.start()
    try:
        while True:
            if process is not None and process.poll() is not None:
                print("\n  [dev] bot process exited with", process.returncode)
                sys.exit(process.returncode)
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        if process is not None:
            process.terminate()
    observer.join()


if __name__ == "__main__":
    main()
