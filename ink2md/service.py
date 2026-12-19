"""Manage one opt-in, per-user macOS LaunchAgent for incremental scans."""

import argparse
import os
import plistlib
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from ink2md.settings import load_settings

LABEL = "org.ink2md.scan"


def agent(interval):
    return {
        "Label": LABEL,
        "ProgramArguments": [sys.executable, "-I", "-m", "ink2md.cli", "scan", "--scheduled"],
        "RunAtLoad": True,
        "StartInterval": interval,
        "ProcessType": "Background",
        "EnvironmentVariables": {
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin"
        },
    }


def launchctl(*args):
    return subprocess.run(["/bin/launchctl", *args], capture_output=True, text=True, timeout=30)


def manage(action, interval):
    folder = Path.home() / "Library" / "LaunchAgents"
    path = folder / f"{LABEL}.plist"
    domain = f"gui/{os.getuid()}"
    target = f"{domain}/{LABEL}"
    if path.is_symlink():
        raise ValueError(f"Refusing to manage a symlink at {path}")
    saved = plistlib.loads(path.read_bytes()) if path.exists() else None
    if saved is not None and (not isinstance(saved, dict) or saved.get("Label") != LABEL):
        raise ValueError(f"Unexpected LaunchAgent at {path}")
    result = launchctl("print", target)
    loaded = result.returncode == 0
    if (
        not loaded
        and result.returncode not in (3, 113)
        and "Could not find service" not in result.stderr
    ):
        raise ValueError(f"Cannot query the macOS login session. {result.stderr.strip()}")

    if action == "status":
        if not loaded:
            print(
                "Installed but not loaded. Run service start."
                if saved
                else "Automatic scans are off."
            )
            return 0
        print("Automatic scans enabled.")
        if saved:
            print(f"Interval in seconds: {saved['StartInterval']}")
        # launchctl also prints states for nested resource groups.
        fields = {"state", "last exit code", "last terminating signal"}
        for line in result.stdout.splitlines():
            key, _, value = line.strip().partition(" = ")
            if key in fields and value:
                print(line.strip())
                fields.remove(key)
        return 0

    if action == "stop":
        if loaded:
            result = launchctl("bootout", target)
            if result.returncode:
                raise ValueError(f"Could not stop scans. {result.stderr.strip()}")
        path.unlink(missing_ok=True)
        print("Automatic scans are off.")
        return 0

    if loaded:
        print("Already enabled. To change the interval, stop the service and start it again.")
        return 0
    source, destination, configured, _, _ = load_settings()
    if not configured or not source.is_dir() or not destination.is_dir():
        raise ValueError("Run ink2md setup with existing source and destination folders first.")
    if saved:
        if saved != agent(saved.get("StartInterval")):
            raise ValueError("Existing job differs. Run ink2md service stop before reinstalling.")
        interval = saved["StartInterval"]
    else:
        folder.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=folder) as temp:
            plistlib.dump(agent(interval), temp)
            temp.flush()
            os.link(temp.name, path)
    result = launchctl("bootstrap", domain, str(path))
    if result.returncode:
        if not saved:
            path.unlink(missing_ok=True)
        raise ValueError(f"Could not start scans. {result.stderr.strip()}")
    print(f"Automatic scans enabled now and at login, every {interval} seconds.")
    return 0


def service(argv):
    parser = argparse.ArgumentParser(prog="ink2md service", description="Automatic scans on macOS")
    commands = parser.add_subparsers(dest="action", required=True)
    start = commands.add_parser("start", help="Scan now, at login and periodically")
    start.add_argument(
        "--interval", type=int, default=300, help="Seconds between scans (default 300)"
    )
    commands.add_parser("status", help="Show the job state and last exit code")
    commands.add_parser("stop", help="Unload the job and remove it from login")
    args = parser.parse_args(argv)
    interval = getattr(args, "interval", None)
    if interval is not None and not 30 <= interval <= 86400:
        parser.error("--interval must be between 30 and 86400 seconds")
    try:
        if sys.platform != "darwin":
            raise ValueError("Automatic scans require macOS.")
        return manage(args.action, interval)
    except (OSError, ValueError, plistlib.InvalidFileException, subprocess.TimeoutExpired) as error:
        print(f"Service error: {error}", file=sys.stderr)
        return 1
