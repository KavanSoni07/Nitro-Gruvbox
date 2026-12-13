"""Transactional desktop installation. Only fixed system targets use sudo."""
import argparse
import fcntl
import os
from pathlib import Path
import re
import shutil
import signal
import sys
import stat
import subprocess
import tempfile
from xml.sax.saxutils import escape

import journal
from integrity import digest, fingerprint, inventory, verify_copy
from desktop import verify_idle, capabilities, prepare_rollback
from review import CONFIG, CURSORS, FONT, IMAGES, LOGIN_IMAGE, LOGIN_SOURCE, check, verify

HOME = Path.home()
BASE = HOME / ".local/state/nitrogod"
SNAP = Path("snapshot")
HELPERS = ".config/xfce4/helpers.rc"
AUTOSTART = ".config/autostart/nitrogod-wallpaper.desktop"
SCRIPT = ".local/lib/nitrogod/wallpaper.py"
SYSTEM = {
    "usr/share/themes/Gruvbox-Dark": ".themes/Gruvbox-Dark",
    **{"usr/share/icons/" + n: ".local/share/icons/" + n for n in ("Gruvbox-Plus-Dark",)},
    "usr/local/share/fonts/Nitrogod-JetBrainsMono": FONT,
    "usr/share/backgrounds/" + LOGIN_IMAGE: LOGIN_SOURCE,
    "etc/lightdm/slick-greeter.conf": "slick-greeter.conf",
    "etc/lightdm/lightdm.conf.d/99-nitrogod.conf": "greeter.conf",
}
USER = sorted(CONFIG | {FONT, HELPERS, AUTOSTART, SCRIPT, "powerlevel10k",
                        ".themes/GruvTahoe", *[v for v in SYSTEM.values() if v.startswith(".")],
                        *("Pictures/" + n for n in IMAGES)})
LEGACY = {"usr/share/icons/" + n: ".local/share/icons/" + n for n in CURSORS}
ID = re.compile(r"restore\.[a-z0-9_]{8}")

# Generated per user. Runs inside XFCE, where the active connector names exist.
WALLPAPER = r'''from pathlib import Path
import os, re, subprocess, time

query = ["xfconf-query", "-c", "xfce4-desktop"]
image = str(Path.home() / "Pictures/mountain.png")
for attempt in range(20):
    time.sleep(1)
    if subprocess.run(["pgrep", "-u", str(os.getuid()), "-x", "xfdesktop"],
                      stdout=subprocess.DEVNULL).returncode:
        continue
    outputs = subprocess.run(["xrandr", "--query"], capture_output=True, text=True).stdout
    names = re.findall(r"^([A-Za-z0-9_.:-]+) connected (?:primary )?\d+x\d+", outputs, re.M)
    if not names:
        continue
    keys = subprocess.check_output(query + ["-l"], text=True).splitlines()
    paths = {k for k in keys if k.startswith("/backdrop/") and k.endswith("/last-image")}
    paths.update(f"/backdrop/screen0/monitor{n}/workspace0/last-image" for n in names)
    for key in sorted(paths):
        flags = [] if key in keys else ["-n", "-t", "string"]
        subprocess.run(query + ["-p", key, *flags, "-s", image], check=True)
    if all(subprocess.check_output(query + ["-p", k], text=True).strip() == image for k in paths):
        (Path.home() / ".config/autostart/nitrogod-wallpaper.desktop").unlink(missing_ok=True)
        break
'''


def parents(path, base):
    current = base
    for part in path.relative_to(base).parent.parts:
        current /= part
        check(not current.is_symlink(), f"Refusing linked parent {current}")
        check(not current.exists() or current.is_dir(), f"Invalid parent {current}")


def prepare(work):
    # Extract only after checking every member of each archive. No destination is live.
    assets = {}
    sums = verify(SNAP, extract=work / "assets", fingerprints=assets)
    tree = work / "home"
    # Only copy verified inventory members. Reject changes since verification.
    for rel, expected in sums.items():
        if not (rel.startswith("home/") or rel in (LOGIN_SOURCE, "slick-greeter.conf")):
            continue
        data = (SNAP / rel).read_bytes()
        check(digest(data) == expected, f"Snapshot changed during staging: {rel}")
        (work / rel).parent.mkdir(parents=True, exist_ok=True)
        with (work / rel).open("xb") as out:
            out.write(data)
    # A Git checkout on a shared volume may inherit group-writable modes.
    for folder, _, _ in os.walk(tree):
        Path(folder).chmod(0o700)
    for kind, prefix in (("themes", ".themes"), ("icons", ".local/share/icons")):
        parent = tree / prefix
        parent.mkdir(parents=True, exist_ok=True)
        for src in (work / "assets" / kind).iterdir():
            src.rename(parent / src.name)
    (work / "assets/powerlevel10k").rename(tree / "powerlevel10k")
    for name in CONFIG:
        path = tree / name
        home = escape(str(HOME), {'"': "&quot;"}) if name.endswith(".xml") else str(HOME)
        path.write_text(path.read_text().replace("@HOME@", home))
        path.chmod(0o600)
    for image in IMAGES:
        (tree / "Pictures" / image).chmod(0o644)
    # Preserve preferences for browsers, mail and file managers.
    helpers = HOME / HELPERS
    data = helpers.read_text() if helpers.is_file() and not helpers.is_symlink() else ""
    data = re.sub(r"(?m)^TerminalEmulator=.*\n?", "", data)
    (tree / HELPERS).write_text(data.rstrip() + "\nTerminalEmulator=qterminal\n")
    for rel in (AUTOSTART, SCRIPT):
        (tree / rel).parent.mkdir(exist_ok=True, parents=True)
    (tree / SCRIPT).write_text(WALLPAPER)
    exec_path = str(HOME / SCRIPT).replace("%", "%%")
    (tree / AUTOSTART).write_text(
        "[Desktop Entry]\nType=Application\nName=Apply desktop wallpaper\nOnlyShowIn=XFCE;\n"
        f'Exec=/usr/bin/python3 "{exec_path}"\n')
    greeter = b"[Seat:*]\ngreeter-session=slick-greeter\n"
    (work / "greeter.conf").write_bytes(greeter)
    fonts = {".": "d"}
    fonts.update({name.split("/")[-1]: "f" + sha for name, sha in sums.items()
                  if name.startswith("home/" + FONT + "/")})
    expected = {FONT: fingerprint(fonts), "greeter.conf": fingerprint({".": "f" + digest(greeter)})}
    for name in (LOGIN_SOURCE, "slick-greeter.conf"):
        expected[name] = fingerprint({".": "f" + sums[name]})
    for name in (".themes/Gruvbox-Dark", ".local/share/icons/Gruvbox-Plus-Dark",
                 ".themes/GruvTahoe", "powerlevel10k"):
        expected[name] = assets[Path(name).name]
    for name in USER:
        path = tree / name
        check(path.exists() and not path.is_symlink(), f"Missing staged target {name}")
        check_permissions(path)
    for name, signature in expected.items():
        path = (tree if name in USER else work) / name
        check(inventory(path) == signature, f"Staging differs from verified snapshot: {name}")
    return tree, expected


def check_permissions(path):
    def validate(entry):
        info = entry.lstat()
        check(info.st_uid == os.getuid(), f"Wrong owner {entry}")
        if not stat.S_ISLNK(info.st_mode):
            check(not info.st_mode & 0o6022 and info.st_mode & stat.S_IRUSR,
                  f"Unsafe permissions {entry}")
    validate(path)
    if path.is_dir():
        for entry in path.rglob("*"):
            validate(entry)


def admin(*args, capture=False):
    return subprocess.run(["sudo", "--", *args], check=True,
                          stdout=subprocess.PIPE if capture else None)


def approve():
    if input("Approve sudo for shared assets, Slick Greeter and system backups? [y/N] ").lower() != "y":
        raise SystemExit("Cancelled")
    subprocess.run(["sudo", "-v"], check=True)


def move(src, dst, system):
    # No fallback to copy/delete across filesystems. Each rename is atomic.
    if system:
        admin("mv", "--no-copy", "-T", "--", src, dst)
    else:
        src.rename(dst)


def exists(path, system):
    if system:
        # A denied sudo call must never be treated as a missing backup.
        result = admin("sh", "-c", 'if test -e "$1" || test -L "$1"; then echo yes; else echo no; fi',
                       "exists", path, capture=True)
        check(result.stdout in (b"yes\n", b"no\n"), "Could not check backup")
        return result.stdout == b"yes\n"
    return os.path.lexists(path)


def targets(save, system):
    version = journal.layout(save)
    # Legacy names are rollback destinations only. Never collect or install them.
    shared = list(SYSTEM)
    users = list(USER)
    if version < 3:
        shared = ["usr/share/backgrounds/macOS-Mojave-Dark.jpg"
                  if n == "usr/share/backgrounds/" + LOGIN_IMAGE else n for n in shared]
        users.extend(("Pictures/city_sunset.png", "Pictures/gruvbox_image40.png",
                      "Pictures/brown_city_planet_w.jpg"))
    if version == 1:
        shared.extend(LEGACY)
        users.extend(LEGACY.values())
    if system:
        vault = Path("/var/backups") / ("nitrogod-" + save.name)
        for name in shared:
            yield True, Path("/") / name, vault / name, "system/" + name
    for name in sorted(users):
        yield False, HOME / name, save / "files" / name, "user/" + name


def record(path, value):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Keep unfinished writes outside the record tree.
    base = next(p for p in path.parents if ID.fullmatch(p.name))
    with tempfile.NamedTemporaryFile(dir=base, delete=False) as temp:
        temp.write(value.encode())
        temp.flush()
        os.fsync(temp.fileno())
    os.replace(temp.name, path)


def rollback(save, system, *, interactive=False):
    items = list(targets(save, system))
    status, records = journal.validate(save, system, items)
    if interactive:
        prepare_rollback()
        # Revalidate after service prompts and waiting, before changing the journal.
        check(journal.validate(save, system, items) == (status, records),
              "Rollback journal changed during session cleanup. Retry rollback.")
    for privileged, dest, slot, key in items:
        if key not in records:
            continue
        parents(dest, Path("/") if privileged else HOME)
        if privileged:
            admin("/usr/bin/python3", "-I", "-S", "-c", journal.SLOT_CHECK, slot,
                  str(journal.layout(save)), records[key])
        old = exists(slot / "old", privileged)
        if records[key] == "absent":
            check(not old, f"Unexpected original for {dest}")
        elif status == "installed":
            check(old, f"Missing original for {dest}")
        if status == "installed" or old or records[key] == "absent":
            check(not exists(slot / "replaced", privileged) or
                  (status == "rolling back" and not exists(dest, privileged)),
                  f"Rollback conflict at {dest}")
    if interactive:
        verify_idle(True)
    record(save / "status", "rolling back")
    for privileged, dest, slot, key in reversed(items):
        if key not in records:
            continue
        marker = save / "journal" / key
        before = records[key]
        parents(dest, Path("/") if privileged else HOME)
        old = slot / "old"
        replaced = slot / "replaced"
        # Missing old with an existing marker means backup never moved or undo finished.
        if before == "absent" or exists(old, privileged):
            if exists(dest, privileged):
                check(not exists(replaced, privileged), f"Rollback conflict at {dest}")
                move(dest, replaced, privileged)
            if before == "existing":
                move(old, dest, privileged)
        marker.unlink()
    record(save / "status", "reverted")
    print(f"Reverted {save.name}")


def install(save, work, tree, system, expected):
    if system:
        admin("mkdir", "-m700", Path("/var/backups") / ("nitrogod-" + save.name))
    items = list(targets(save, system))
    pending = {}
    for privileged, dest, slot, key in items:
        parents(dest, Path("/") if privileged else HOME)
        if privileged:
            rel = dest.relative_to("/").as_posix()
            source = SYSTEM[rel]
            src = (tree if source.startswith(".") else work) / source
            admin("mkdir", "-p", "-m755", dest.parent, slot)
            new = slot / "new"
            admin("cp", "-RP", "--no-preserve=ownership", "--", src, new)
            admin("chown", "-hR", "root:root", new)
            verify_copy(admin, new, expected[source])
            admin("chmod", "-R", "u=rwX,go=rX", new)
            invalid = admin("find", new, "(", "!", "-user", "root", "-o", "!", "-group", "root",
                            "-o", "!", "-type", "l", "-perm", "/6022", ")", "-print", "-quit", capture=True)
            check(not invalid.stdout, f"Invalid ownership or permissions for {dest}")
        else:
            new = tree / dest.relative_to(HOME)
            dest.parent.mkdir(parents=True, exist_ok=True)
            slot.mkdir(parents=True)
        pending[key] = new
    # Slow copies and password prompts can outlast the earlier session check.
    verify_idle(system)
    for privileged, dest, slot, key in items:
        parents(dest, Path("/") if privileged else HOME)
        new = pending[key]
        had = exists(dest, privileged)
        before = "existing" if had else "absent"
        if privileged:
            admin("sh", "-c", 'set -C; umask 077; printf %s "$1" > "$2"',
                  "receipt", before, slot / "receipt")
        record(save / "journal" / key, before)
        if had:
            move(dest, slot / "old", privileged)
        move(new, dest, privileged)
        if not privileged:
            check(dest.stat().st_uid == os.getuid(), f"Wrong owner {dest}")
    record(save / "status", "installed")


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--system", action="store_true")
    group.add_argument("--user", action="store_true")
    group.add_argument("--rollback", metavar="ID")
    args = parser.parse_args()
    check(os.getuid() != 0 and HOME.is_absolute() and HOME != Path("/"), "Use your desktop account")
    check(not re.search(r'[\x00-\x1f"\\$`]', str(HOME)), "Unsupported HOME for desktop entries")
    if args.rollback is None:
        verify_idle(args.system)
    os.umask(0o077)
    parents(BASE / "lock", HOME)
    BASE.mkdir(mode=0o700, parents=True, exist_ok=True)
    check(BASE.stat().st_uid == os.getuid(), "Invalid backup ownership")
    BASE.chmod(0o700)
    lock = os.open(BASE, os.O_RDONLY)
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    active = [p for p in BASE.glob("restore.*") if ID.fullmatch(p.name)
              and journal.state(p) != "reverted"]
    latest = max(active, key=lambda p: (p / "status").stat().st_mtime_ns, default=None)
    if args.rollback is not None:
        check(latest and latest.name == args.rollback, f"Undo newest active restore first: {latest}")
        system = journal.is_system(latest)
        if system:
            capabilities()
            approve()
        rollback(latest, system, interactive=True)
    else:
        check(not latest or (latest / "status").read_text() == "installed",
              f"Roll back interrupted restore first: {latest}")
        for name in USER:
            parents(HOME / name, HOME)
        with tempfile.TemporaryDirectory(prefix="stage.", dir=BASE) as staging:
            work = Path(staging)
            capabilities(assets=True, shared=args.system)
            tree, expected = prepare(work)
            if args.system:
                approve()
            verify_idle(args.system)
            save = Path(tempfile.mkdtemp(prefix="restore.", dir=BASE))
            if args.system:
                (save / "system").touch(exist_ok=False)
            record(save / "layout", journal.CURRENT_LAYOUT)
            record(save / "status", "installing")
            print("Rollback ID", save.name, flush=True)
            try:
                install(save, work, tree, args.system, expected)
            except BaseException:
                print(f"Installation failed. Attempting rollback of {save.name}", flush=True)
                verify_idle(args.system)
                rollback(save, args.system)
                raise
    if shutil.which("fc-cache"):
        cache = subprocess.run(["fc-cache", "-f", HOME / ".local/share/fonts"])
        if cache.returncode:
            print("Font cache refresh failed. Retry fc-cache -f after login.", file=sys.stderr)
    print("Finished. Log in to XFCE when ready.")


if __name__ == "__main__":
    def interrupted(signum, frame):
        raise InterruptedError(f"Signal {signum}")
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGHUP, interrupted)
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        raise SystemExit("Interrupted. Check docs/rollback.md before starting LightDM.")
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error))
