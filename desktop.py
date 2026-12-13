"""Kali virtual-console setup and read-only restore guards."""
import os
import re
from pathlib import Path
import signal
import shutil
import subprocess
import sys
import time

UID = str(os.getuid())
DESKTOP = ("xfce4-session", "xfdesktop", "xfce4-panel", "xfwm4", "xfsettingsd")
RECOVERY = ("Stay on this console if rollback is needed. Once files are consistent, "
            "run sudo systemctl start lightdm to return to graphical login.")


def output(*args):
    if args[:2] == ("loginctl", "show-session") and args[2] != "self":
        return subprocess.check_output(args, text=True, stderr=subprocess.PIPE,
                                       env=dict(os.environ, LC_ALL="C")).strip()
    return subprocess.check_output(args, text=True).strip()


def capabilities(assets=False, shared=True):
    commands = ["loginctl", "pgrep"]
    if shared:
        commands += ["sudo", "mv", "find"]
    missing = [c for c in commands if not shutil.which(c)]
    if missing:
        raise ValueError("Missing commands: " + ", ".join(missing))
    if shared and "--no-copy" not in output("mv", "--help"):
        raise ValueError("Install a newer GNU coreutils with mv --no-copy before proceeding.")
    if assets:
        paths = [Path("/usr/share/fonts/truetype/jetbrains-mono") / f"JetBrainsMono{style}.ttf"
                 for style in ("-Regular", "-Bold", "NL-Regular")]
        paths += [Path("/usr/share/icons") / f"Bibata-{style}-Classic/cursors/left_ptr"
                  for style in ("Original", "Modern")]
        if not all(p.is_file() for p in paths):
            raise ValueError("Missing JetBrains Mono or Bibata assets. Run ./install.sh first.")


def session_ids():
    return [row.split()[0] for row in
            output("loginctl", "list-sessions", "--no-legend", "--no-pager").splitlines()]


def sessions(shared, *, closing=None):
    """Only rollback cleanup separates inactive closing sessions from blockers."""
    active = []
    for sid in session_ids():
        if not re.fullmatch(r"[A-Za-z0-9_]+", sid):
            raise ValueError("Unexpected loginctl output. Inspect loginctl list-sessions.")
        extra = ("-p", "State", "-p", "Active") if closing is not None else ()
        try:
            data = output("loginctl", "show-session", sid, "-p", "User", "-p", "Type",
                          "-p", "Class", "-p", "Service", *extra)
        except subprocess.CalledProcessError as exc:
            # LightDM can retire a session between enumeration and inspection.
            missing = f"Failed to get path for session '{sid}': No session '{sid}' known"
            detail = (exc.stderr or "").strip()
            if exc.returncode == 1 and detail == missing and sid not in session_ids():
                continue
            if detail:
                print(detail, file=sys.stderr)
            raise
        props = dict(line.split("=", 1) for line in data.splitlines())
        if not all(props.get(k) for k in ("User", "Type", "Class")) or not props["User"].isdigit():
            raise ValueError(f"Cannot identify session {sid}. Check loginctl and retry.")
        if props["Class"] == "greeter":
            continue
        if props["Class"] in ("manager", "manager-early", "background", "background-light"):
            if props["Type"] == "unspecified" and not props.get("Service", "").startswith("lightdm"):
                continue
        if props["Type"] not in ("tty", "x11", "wayland", "mir", "web"):
            raise ValueError(f"Cannot rule out graphical activity in session {sid}. Check loginctl.")
        if props["Type"] != "tty" or props.get("Service", "").startswith("lightdm"):
            if props["User"] == UID:
                label = f'{props["Type"]} session {sid}'
                if (closing is not None and props["Type"] == "x11"
                        and props.get("State") == "closing" and props.get("Active") == "no"):
                    closing.append(label)
                else:
                    active.append(label)
            elif shared:
                raise ValueError(f"Another account has graphical session {sid}. "
                                 "Wait for its owner to log out and retry.")
    return active


def running(name):
    status = subprocess.run(["pgrep", "-u", UID, "-x", name],
                            stdout=subprocess.DEVNULL).returncode
    if status not in (0, 1):
        raise ValueError(f"Cannot verify whether {name} is running. Check pgrep.")
    return status == 0


def blockers(shared):
    return sessions(shared) + [name for name in DESKTOP if running(name)]


def verify_idle(shared):
    busy = blockers(shared)
    if busy:
        raise ValueError("Still running: " + ", ".join(busy) +
                         ". Log out of the desktop and retry from a text console.")
    if running("xfconfd"):
        raise ValueError(f"XFCE settings daemon xfconfd remains for UID {UID}. "
                         "See README recovery steps before retrying.")


def lightdm():
    state = output("systemctl", "show", "lightdm.service", "-p", "ActiveState", "--value")
    if state not in ("active", "inactive", "failed"):
        raise ValueError(f"LightDM state is {state or 'unknown'}. Wait and retry from the console.")
    return state == "active"


def consent(prompt):
    if input(prompt + " [y/N] ").strip().lower() != "y":
        raise ValueError("Cancelled. No further installation steps will run.")


def wait_until_clear(probe, message):
    for _ in range(30):
        if not probe():
            return
        time.sleep(0.5)
    raise ValueError(message + " Check loginctl and your processes before retrying.")


def stop_lightdm():
    consent("Stop LightDM? This closes your graphical sessions and may lose unsaved work. "
            "Save everything first.")
    subprocess.run(["sudo", "-v"], check=True)
    sessions(True)  # Check again after the user and password prompts.
    print("Stopping LightDM.", RECOVERY, flush=True)
    subprocess.run(["sudo", "-n", "--", "systemctl", "stop", "lightdm"], check=True)


def stop_settings_daemon(busy):
    if running("xfconfd"):
        consent(f"Stop your lingering XFCE settings daemon (xfconfd, UID {UID}) with TERM?")
        if lightdm() or busy():
            raise ValueError("Desktop activity resumed. Leaving xfconfd alone.")
        result = subprocess.run(["pkill", "-TERM", "-u", UID, "-x", "xfconfd"])
        if result.returncode not in (0, 1):
            raise ValueError("Unable to stop your xfconfd process.")
        wait_until_clear(lambda: running("xfconfd"), "xfconfd is still running.")


def rollback_console():
    if not sys.stdin.isatty() or not re.fullmatch(r"/dev/tty[0-9]+", os.ttyname(0)):
        raise ValueError("Run rollback from a local text console. Use sudo chvt 3 and sign in there.")
    data = output("loginctl", "show-session", "self", "-p", "User", "-p", "Type",
                  "-p", "TTY", "-p", "Service")
    props = dict(line.split("=", 1) for line in data.splitlines())
    if (props.get("User") != UID or props.get("Type") != "tty"
            or props.get("TTY") != Path(os.ttyname(0)).name
            or props.get("Service", "").startswith("lightdm")):
        raise ValueError("Cannot confirm an independent text login. Sign in directly on a Linux TTY.")


def prepare_rollback():
    """Never terminate a logind session. Wait for logind to retire its own records."""
    rollback_console()
    closing = []

    def desktop_busy():
        closing.clear()
        return sessions(True, closing=closing) + [name for name in DESKTOP if running(name)]

    busy = desktop_busy()
    if busy:
        print("Desktop blockers:", ", ".join(busy))
    if lightdm():
        stop_lightdm()
        wait_until_clear(desktop_busy, "Desktop processes or a graphical login remain.")
    elif busy:
        raise ValueError("LightDM is stopped. Log out of the listed desktop and retry rollback.")
    if lightdm() or desktop_busy():
        raise ValueError("Graphical activity resumed. Stay logged out and retry rollback.")
    # A lingering daemon can itself keep the session scope alive. The closing
    # record still blocks every file move, even after the daemon exits.
    stop_settings_daemon(desktop_busy)
    if closing:
        print("Waiting up to 30 seconds for logind to clear inactive, closing",
              ", ".join(closing), flush=True)
        for _ in range(60):
            time.sleep(0.5)
            if lightdm() or desktop_busy() or running("xfconfd"):
                raise ValueError("Desktop activity resumed. Stay logged out and retry rollback.")
            if not closing:
                break
        else:
            raise ValueError("Still closing: " + ", ".join(closing) +
                             ". Rollback has not started. Retry later or boot once with "
                             "systemd.unit=multi-user.target in GRUB and rerun the same rollback "
                             "command. See docs/rollback.md. Do not change the default target.")
    verify_idle(True)
    if lightdm():
        raise ValueError("LightDM restarted. Stay logged out and retry rollback.")


def quiet_desktop():
    busy = blockers(True)
    if busy:
        print("Detected:", ", ".join(busy))
    if lightdm():
        stop_lightdm()
        wait_until_clear(lambda: blockers(True), "Your desktop did not fully exit.")
    elif busy:
        raise ValueError("LightDM is already stopped. Log out of the listed desktop and retry.")
    if lightdm() or blockers(True):
        raise ValueError("Graphical activity resumed. Stay logged out and retry.")
    stop_settings_daemon(lambda: blockers(True))
    verify_idle(True)
    if lightdm():
        raise ValueError("LightDM restarted. Stay logged out and retry setup.")


def setup():
    if os.getuid() == 0 or os.geteuid() == 0:
        raise ValueError("Run ./setup.sh as your normal desktop user without sudo.")
    if not sys.stdin.isatty() or not re.fullmatch(r"/dev/tty[0-9]+", os.ttyname(0)):
        raise ValueError("Use a Linux text console. Run sudo chvt 3 in Kali, then sign in there.")
    if sys.version_info < (3, 11):
        raise ValueError("Install Python 3.11 or newer before setup.")
    capabilities()
    print("[1/5] Checking graphical sessions and snapshot.", flush=True)
    busy = blockers(True)
    if busy:
        print("Detected:", ", ".join(busy))
    subprocess.run(["./restore.sh", "--check"], check=True)
    print("[2/5] Preparing the desktop for package installation.", flush=True)
    quiet_desktop()
    print("[3/5] Installing packages.", flush=True)
    # Wait for APT to finish handling terminal signals before releasing locks.
    with subprocess.Popen(["./install.sh"], pass_fds=(8, 9)) as packages:
        if packages.wait():
            raise ValueError("Package installation stopped. Check APT output before retrying.")
    print("[4/5] Checking again for desktop services started by APT.", flush=True)
    quiet_desktop()
    print("[5/5] Restoring settings and shared assets. Record the rollback ID.", flush=True)
    # subprocess.run can SIGKILL a child on interruption, cutting rollback short.
    # Give restore.py time to handle the console signal and finish its journal.
    with subprocess.Popen(["./restore.sh", "--system"], pass_fds=(8, 9)) as restore:
        status = restore.wait()
        if status:
            raise ValueError(f"Restore exited with status {status}. Check the rollback ID and status.")
    print("Nitro-Gruvbox setup complete. Run sudo systemctl start lightdm to log in, or reboot when ready.")


if __name__ == "__main__":
    def interrupted(signum, frame):
        raise InterruptedError(f"Signal {signum}")

    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGHUP, interrupted)
    try:
        setup()
    except (KeyboardInterrupt, EOFError, OSError, ValueError, subprocess.CalledProcessError) as error:
        try:
            service = "LightDM is running." if lightdm() else "LightDM is stopped or failed."
        except (OSError, ValueError, subprocess.CalledProcessError):
            service = "Check sudo systemctl status lightdm."
        sys.exit(f"Setup stopped: {error or 'interrupted'}. Check the messages above. "
                 f"{service} See docs/rollback.md. {RECOVERY}")
