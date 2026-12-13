"""Validate an entire rollback before moving any user or system target."""
import os
from pathlib import Path
import stat

from review import check

CURRENT_LAYOUT = "3"
STATES = {"installing", "installed", "rolling back", "reverted"}


def private(path, directory=False):
    info = path.lstat()
    kind = stat.S_ISDIR(info.st_mode) if directory else (
        stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= 64)
    check(kind and info.st_uid == os.getuid() and not info.st_mode & 0o6077,
          f"Unsafe backup ownership, type or permissions: {path}")
    if not directory:
        return path.read_text()


def state(save):
    private(save, True)
    value = private(save / "status")
    check(value in STATES, f"Invalid recovery status in {save}")
    return value


def is_system(save):
    flag = save / "system"
    if not os.path.lexists(flag):
        return False
    check(private(flag) == "", "Malformed system flag")
    return True


def layout(save):
    flag = save / "layout"
    if not os.path.lexists(flag):
        return 1
    value = private(flag)
    check(value in ("2", CURRENT_LAYOUT), "Unrecognized journal layout")
    return int(value)


def validate(save, system, targets):
    status = state(save)
    check(status != "reverted" and is_system(save) == system, "Inconsistent rollback state")
    allowed = {key for _, _, _, key in targets}
    directories = {str(p) for key in allowed for p in Path(key).parents}
    records = {}
    journal = save / "journal"
    if os.path.lexists(journal):
        private(journal, True)
        for base, dirs, files in os.walk(journal, onerror=raise_error):
            for name in dirs:
                path = Path(base) / name
                private(path, True)
                check(str(path.relative_to(journal)) in directories, "Unexpected journal directory")
            for name in files:
                path = Path(base) / name
                key = str(path.relative_to(journal))
                check(key in allowed, "Unexpected journal record")
                before = private(path)
                check(before in ("existing", "absent"), "Invalid rollback record")
                records[key] = before
    if status == "installed":
        check(records.keys() == allowed, "Incomplete installed journal. Preserve both backup locations.")
    for privileged, _, slot, key in targets:
        if privileged or key not in records:
            continue
        current = save
        for part in slot.relative_to(save).parts:
            current /= part
            private(current, True)
    return status, records


def raise_error(error):
    raise error


# The vault and all slot ancestors are root-owned. Never follow links within old
# desktop content. Versions 2 and later also bind each user's marker to a root-only receipt.
SLOT_CHECK = r"""
import os, stat, sys
from pathlib import Path
slot, layout, before = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
for path in [*reversed(slot.parents), slot]:
    s = path.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid or s.st_mode & 0o022:
        sys.exit('Unsafe system backup path')
    if path.name.startswith('nitrogod-restore.') and s.st_mode & 0o077:
        sys.exit('System backup must be private')
receipt = slot / 'receipt'
if layout != '1' or os.path.lexists(receipt):
    s = receipt.lstat()
    if (not stat.S_ISREG(s.st_mode) or s.st_uid or s.st_nlink != 1 or
            s.st_mode & 0o022 or s.st_size > 64 or receipt.read_text() != before):
        sys.exit('System receipt does not match the rollback journal')
"""
