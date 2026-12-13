"""Canonical file inventories for comparison across the sudo boundary."""
import hashlib
import os
import stat


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(entries):
    # Paths are sorted, types are explicit and symlink values are never followed.
    return digest(b"".join(os.fsencode(k) + b"\0" + os.fsencode(entries[k]) + b"\0"
                           for k in sorted(entries)))


def inventory(path):
    entries = {}
    for p in [path, *path.rglob("*")]:
        info = p.lstat()
        if stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
            value = "f" + digest(p.read_bytes())
        elif stat.S_ISLNK(info.st_mode):
            value = "l" + os.readlink(p)
        elif stat.S_ISDIR(info.st_mode):
            value = "d"
        else:
            raise ValueError(f"Unexpected file type or hardlink in {p}")
        entries[str(p.relative_to(path))] = value
    return fingerprint(entries)


# Isolated Python receives fixed code, never a checkout filename or shell program.
# Only inspect a new tree inside the private root vault, before recursive chmod.
ROOT_CHECK = r"""
import hashlib, os, stat, sys
from pathlib import Path
root = Path(sys.argv[1])
values = {}
for p in [root, *root.rglob('*')]:
    s = p.lstat()
    if s.st_uid or s.st_gid:
        sys.exit('Expected root-owned staging content')
    if stat.S_ISDIR(s.st_mode):
        value = 'd'
    elif stat.S_ISLNK(s.st_mode) and p != root:
        value = 'l' + os.readlink(p)
    elif stat.S_ISREG(s.st_mode) and s.st_nlink == 1:
        value = 'f' + hashlib.sha256(p.read_bytes()).hexdigest()
    else:
        sys.exit('Invalid staging entry')
    values[str(p.relative_to(root))] = value
actual = hashlib.sha256(b''.join(os.fsencode(k)+b'\0'+os.fsencode(values[k])+b'\0'
                                for k in sorted(values))).hexdigest()
if actual != sys.argv[2]:
    sys.exit('Shared staging integrity check failed')
"""


def verify_copy(admin, new, expected):
    admin("/usr/bin/python3", "-I", "-S", "-c", ROOT_CHECK, new, expected)
