#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
umask 077
(( EUID != 0 )) || { echo 'Use the desktop account.' >&2; exit 1; }
source ./lock.sh
echo 'Maintainer snapshot refresh collects your personal shell and desktop settings.'
echo 'Review all changes for secrets and rights before staging. Use a private checkout.'
read -r -p 'Replace the current snapshot? Type REFRESH to continue: ' answer
[[ $answer == REFRESH ]] || exit 1
stage=$(mktemp -d .collect.XXXXXXXX)
cleanup() {
    if [[ -d $stage/previous && ! -e snapshot ]]; then
        mv -T "$stage/previous" snapshot || return 1
    fi
    rm -rf -- "$stage"
}
trap cleanup EXIT
new=$PWD/$stage/snapshot
mkdir -p "$new/home"
python3 -B - "$new" <<'PY'
from pathlib import Path
import shutil, sys
from review import CONFIG, FONT, FONT_FILES, IMAGES, LOGIN_IMAGE, LOGIN_SOURCE, GREETER_PATH, check

out = Path(sys.argv[1])
home = Path.home()

def copy(src, dest):
    check(not any(p.is_symlink() for p in src.parents), f"Linked parent of {src}")
    check(src.is_file() and not src.is_symlink(), f"Missing or linked source {src}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)

for rel in CONFIG | {"Pictures/" + n for n in IMAGES}:
    copy(home / rel, out / "home" / rel)
fonts = out / "home" / FONT
for name in FONT_FILES:
    copy(home / FONT / name, fonts / name)
copy(home / FONT / "OFL.txt", fonts / "OFL.txt")
copy(Path("/usr/share/doc/fonts-jetbrains-mono/copyright"), fonts / "copyright")
copy(Path("/etc/lightdm/slick-greeter.conf"), out / "slick-greeter.conf")
# Keep the release path even on a desktop installed with an earlier preview.
greeter = out / "slick-greeter.conf"
greeter.write_text(greeter.read_text().replace(
    "background=/usr/share/backgrounds/macOS-Mojave-Dark.jpg", "background=" + GREETER_PATH))
if LOGIN_SOURCE == LOGIN_IMAGE:
    copy(Path(GREETER_PATH), out / LOGIN_IMAGE)
PY
if [[ -e $HOME/powerlevel10k/.git ]]; then
    git -C "$HOME/powerlevel10k" archive --format=tar.gz HEAD > "$new/powerlevel10k.tar.gz"
else
    echo 'Keeping the bundled Powerlevel10k source. Prompt changes come from .p10k.zsh.'
    cp snapshot/powerlevel10k.tar.gz "$new/"
fi
pack() {
    local name=$1 base=$2
    shift 2
    tar --sort=name --mtime=@0 --numeric-owner --owner=0 --group=0 --hard-dereference \
        --mode='u=rwX,go=rX' -C "$base" -czf "$new/$name.tar.gz" -- "$@"
}
pack themes "$HOME/.themes" Gruvbox-Dark GruvTahoe
pack icons "$HOME/.local/share/icons" Gruvbox-Plus-Dark
python3 -B review.py --sanitize "$new"
(cd "$new" && sha256sum --quiet -c SHA256SUMS)
if [[ -e snapshot || -L snapshot ]]; then
    [[ -d snapshot && ! -L snapshot && -f snapshot/SHA256SUMS ]]
    mv -T snapshot "$stage/previous"
fi
mv -T "$new" snapshot
echo 'Snapshot refreshed. Review your Git diff before committing.'
