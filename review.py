"""Read-only snapshot validation. Only backup's private staging area may be sanitized."""
import argparse
import hashlib
import io
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tarfile
from integrity import digest, fingerprint
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

XF = ".config/xfce4/xfconf/xfce-perchannel-xml/"
CHANNELS = ("xfce4-desktop", "xfce4-panel", "xfwm4", "xsettings",
            "xfce4-keyboard-shortcuts", "xfce4-notifyd")
IMAGES = ("mountain.png",)
FONT = ".local/share/fonts/JetBrainsMono"
LOGIN_IMAGE = "nitro-gruvbox-login.png"
# Switch to LOGIN_IMAGE only when a separate reviewed PNG is supplied.
LOGIN_SOURCE = "home/Pictures/mountain.png"
GREETER_PATH = "/usr/share/backgrounds/" + LOGIN_IMAGE
CURSORS = tuple(f"Bibata-{family}-{color}" for family in ("Modern", "Original")
                for color in ("Classic", "Ice", "Amber"))
ASSETS = {
    "icons": ("Gruvbox-Plus-Dark/index.theme",),
    "themes": ("Gruvbox-Dark/gtk-3.0/gtk.css", "GruvTahoe/xfwm4/themerc"),
    "powerlevel10k": ("powerlevel10k.zsh-theme", "internal/p10k.zsh", "gitstatus/install"),
}
CONFIG = {
    ".zshrc", ".p10k.zsh", ".xsessionrc", ".config/fastfetch/config.jsonc",
    ".config/qterminal.org/qterminal.ini", ".config/qt6ct/qt6ct.conf",
    ".config/qt6ct/colors/Gruvbox-Dark.conf", ".config/xfce4/desktop/accels.scm",
    ".local/share/qterminal/color-schemes/Gruvbox Dark.colorscheme",
    *(XF + ch + ".xml" for ch in CHANNELS),
}
REQUIRED = {LOGIN_SOURCE, "slick-greeter.conf", *(k + ".tar.gz" for k in ASSETS),
            *("home/" + name for name in CONFIG), *("home/Pictures/" + name for name in IMAGES),
            f"home/{FONT}/copyright", f"home/{FONT}/OFL.txt"}
# XFCE monospace, QTerminal/Slick Greeter and Qt6ct use three different families.
FONT_FILES = {
    f"{family}-{style}.ttf"
    for family in ("JetBrainsMonoNLNerdFont", "JetBrainsMonoNLNerdFontMono", "JetBrainsMonoNerdFontMono")
    for weight in ("Regular", "Bold", "ExtraBold", "ExtraLight", "Light", "Medium", "SemiBold", "Thin")
    for style in (weight, "Italic" if weight == "Regular" else weight + "Italic")
}
REQUIRED.update(f"home/{FONT}/{name}" for name in FONT_FILES)

SECRET = re.compile(
    rb"""(?ix)(?:password|passwd|secret|token|api[_-]?key|authorization|credential|private[_-]?key)["']?\s*[:=]\s*\S"""
    rb"|-----BEGIN\s+[A-Z0-9 ]*PRIVATE\s+KEY|://[^/\s:]{1,128}:[^/\s]{1,256}@|Bearer\s+\S+"
    rb"|gh[pousr]_\w{20}|github_pat_|(?:AKIA|ASIA)[A-Z0-9]{16}|\bsk-[\w-]{20}|--password\s"
    rb"|glpat-[a-z0-9_-]{16,}|oauth_token\s*[:=]\s*\S|eyJ[\w-]{20,}\.eyJ"
    rb"|xox[baprs]-[\w-]{12}|AIza[\w-]{35}")
HOME_PATH = re.compile(rb"""(?:^|[\s"'=:;(])/home/[^/\s"'<>]+""", re.M)
PRIVATE = re.compile(r"(?i)(^|/)(\.git|\.ssh|\.aws|\.gnupg|\.env|\.netrc|\.config/gh|\.git-credentials|"
                     r"\.zsh_history|\.bash_history|id_rsa|id_ed25519)(/|$)|\.(pem|ovpn|p12|key|pfx)$")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def safe_name(name):
    check(name and not name.startswith("/") and "\\" not in name and
          not re.match(r"^[A-Za-z]:", name) and all(ord(c) >= 32 for c in name) and
          not set(name.split("/")) & {"", ".", ".."} and not PRIVATE.search(name),
          f"Unsafe or private path {name!r}")


def scan(data, name):
    hit = SECRET.search(data)
    if hit:
        line = data.count(b"\n", 0, hit.start()) + 1
        raise ValueError(f"Possible credential in {name} line {line}")
    if b"/home/" in data:
        check(not HOME_PATH.search(data), f"Local path in {name}")


def archive(path, kind, dest=None, payload=None, expected=None):
    """Validate the complete graph before writing. Create links last, never follow them."""
    seen, links, files, dirs = set(), {}, set(), set()
    hashes = {}
    total = 0
    roots = {s.split("/")[0] for s in ASSETS[kind]}
    stream = io.BytesIO(payload) if payload is not None else None
    with tarfile.open(path, "r:gz", fileobj=stream) as tar:
        for item in tar:
            n = item.name
            safe_name(n)
            check(kind == "powerlevel10k" or n.split("/")[0] in roots, f"Unexpected asset {n}")
            check(n not in seen, f"Duplicate {n}")
            check(item.issym() or not item.mode & 0o6002, f"Unsafe mode {n}")
            seen.add(n)
            total += item.size
            check(len(seen) <= 80000 and 0 <= item.size <= 32 << 20 and total <= 512 << 20,
                  f"Archive size limit exceeded in {path}")
            if item.issym():
                safe_name(item.linkname)
                links[n] = str(PurePosixPath(n).parent / item.linkname)
            elif item.isdir():
                dirs.add(n)
            else:
                check(item.isreg() and not item.issparse(), f"Unsupported member {n}")
                if kind == "icons":
                    check(n.endswith((".svg", ".svgz", ".png", ".theme")), f"Unexpected icon {n}")
                files.add(n)
                data = tar.extractfile(item).read()
                hashes[n] = "f" + digest(data)
                if kind == "powerlevel10k":
                    # Upstream parser variables and documentation examples.
                    data = re.sub(rb"/home/(?:romka|username|user)/", b"~/", data)
                    if n == "internal/parser.zsh":
                        data = re.sub(rb"\btoken(?=\s*(?:==|::|=\$))", b"lexeme", data)
                if b"\0" not in data[:4096]:
                    scan(data, n)
                else:
                    check(b"PRIVATE KEY-----" not in data, f"Private key in {n}")
        check(set(ASSETS[kind]) <= files, f"Missing required files in {path}")
        for n in seen:
            parent = n.rpartition("/")[0]
            while parent:
                check(parent not in links and parent not in files, f"Invalid parent {parent}")
                parent = parent.rpartition("/")[0]
        for n, target in links.items():
            visited = {n}
            while target in links:
                check(target not in visited, f"Cyclic link {n}")
                visited.add(target)
                target = links[target]
            check(target in files or target in dirs, f"Dangling link {n}")
        if expected is not None:
            for root in roots if kind != "powerlevel10k" else ("",):
                entries = {".": "d"}
                for item in tar.getmembers():
                    if root and not item.name.startswith(root + "/"):
                        continue
                    rel = PurePosixPath(item.name).relative_to(root)
                    for parent in rel.parents:
                        entries[str(parent)] = "d"
                    entries[str(rel)] = ("l" + item.linkname if item.issym() else
                                         "d" if item.isdir() else hashes[item.name])
                expected[root or kind] = fingerprint(entries)
        if dest is None:
            return
        dest.mkdir(mode=0o755, parents=True, exist_ok=False)
        for item in tar.getmembers():
            out = dest / item.name
            if item.isdir():
                out.mkdir(parents=True, exist_ok=True)
            elif item.isreg():
                out.parent.mkdir(parents=True, exist_ok=True)
                with out.open("xb") as f:
                    f.write(tar.extractfile(item).read())
                out.chmod(0o755 if kind == "powerlevel10k" and item.mode & 0o111 else 0o644)
        for item in (m for m in tar.getmembers() if m.issym()):
            n = item.name
            out = dest / n
            out.parent.mkdir(parents=True, exist_ok=True)
            out.symlink_to(item.linkname)


def inventory(root):
    check(root.is_dir() and not root.is_symlink(), "Invalid snapshot directory")
    names = set()
    for path in root.rglob("*"):
        mode = path.lstat().st_mode
        check(stat.S_ISDIR(mode) or stat.S_ISREG(mode), f"Link or special file {path}")
        if stat.S_ISDIR(mode):
            continue
        name = path.relative_to(root).as_posix()
        safe_name(name)
        check(not mode & 0o6113 and path.stat().st_size < 100 << 20, f"Unsafe mode or size {name}")
        if name != "SHA256SUMS":
            names.add(name)
    check(REQUIRED <= names, f"Missing files {sorted(REQUIRED - names)}")
    check(names == REQUIRED, f"Unexpected files {sorted(names - REQUIRED)}")
    return names


def manifest(text):
    result = {}
    for i, line in enumerate(text.splitlines(), 1):
        match = re.fullmatch(r"([0-9a-fA-F]{64})  (?:\./)?(.+)", line)
        check(match, f"Invalid SHA256SUMS line {i}")
        digest, name = match.groups()
        safe_name(name)
        check(name not in result and name != "SHA256SUMS", f"Duplicate or recursive entry {name}")
        result[name] = digest.lower()
    check(result, "Empty SHA256SUMS")
    return result


def clean(name, data):
    home = os.environ["HOME"]
    if name.endswith(".xml"):
        home = escape(home, {'"': "&quot;"})
    if name in (".zshrc", ".p10k.zsh", ".xsessionrc"):
        data = data.replace(home + "/", "$HOME/")
    else:
        data = data.replace(home + "/", "@HOME@/")
    if name.endswith("qterminal.ini"):
        data = re.sub(r"(?ms)^\[Sessions\]\n.*?(?=^\[|\Z)", "[Sessions]\nsize=0\n\n", data)
        data = re.sub(r"(?m)^(pos|size)=@(?:Point|Size).*\n", "", data)
    if name.endswith("qt6ct.conf"):
        data = re.sub(r"(?m)^geometry=@ByteArray.*\n", "", data)
    if name == ".zshrc":
        data = re.sub(r"(?m)^(?:alias burp=.*-javaagent:.*|# bWAPP Docker Management|alias bwapp-.*)\n", "", data)
        if '(( $+commands[go] ))' not in data:
            data = data.replace('export PATH="$PATH:$(go env GOPATH)/bin"', '(( $+commands[go] )) && export PATH="$PATH:$(go env GOPATH)/bin"')
        if "POWERLEVEL9K_DISABLE_CONFIGURATION_WIZARD=true" not in data:
            data = data.replace("source ~/powerlevel10k/", "typeset -g POWERLEVEL9K_DISABLE_CONFIGURATION_WIZARD=true\nsource ~/powerlevel10k/")
    if name == ".p10k.zsh":
        data = re.sub(r"^# Generated by Powerlevel10k .*\n", "", data)
        data = data.replace("/home/username/file", "~/file").replace("/some/not/home/directory/file", "/some/directory/file")
    if name.endswith(".xml"):
        tree = ET.fromstring(data)
        for parent in tree.iter():
            for node in list(parent):
                key = node.get("name", "")
                if key in ("recent", "known-items", "known-legacy-items", "known_applications", "output-name"):
                    parent.remove(node)
                if key == "CursorThemeSize" and node.get("type") == "empty":
                    node.attrib.update(type="int", value="24")
        if name.endswith("xfce4-desktop.xml"):
            screen = tree.find(".//property[@name='screen0']")
            monitors = [m for m in screen if m.get("name", "").startswith("monitor")]
            template = next((m for m in monitors if m.find(".//property[@name='last-image'][@type='string']") is not None), None)
            check(template is not None, "Missing desktop image")
            for m in monitors:
                if m is not template:
                    screen.remove(m)
            template.set("name", "monitor0")
        ET.indent(tree)
        data = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(tree, encoding="unicode") + "\n"
    return data


def check_greeter(data):
    backgrounds = [line.strip() for line in data.splitlines()
                   if re.match(rb"(?i)^\s*background\s*=", line)]
    check(backgrounds == [b"background=" + GREETER_PATH.encode()],
          "Expected one approved Slick Greeter background")


def verify(root, sanitize=False, extract=None, fingerprints=None):
    names = inventory(root)
    sums = root / "SHA256SUMS"
    if sanitize:
        check(root.parent.name.startswith(".collect.") and not sums.exists(), "Only sanitize new backup staging trees")
        for name in CONFIG:
            path = root / "home" / name
            data = clean(name, path.read_text())
            check(path.stat().st_nlink == 1, f"Refusing hard-linked staging file {name}")
            path.write_text(data)
    else:
        expected = manifest(sums.read_text())
        check(names == set(expected), "Manifest and snapshot file sets differ")
    lines = []
    for name in sorted(names):
        path = root / name
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if not sanitize:
            check(digest == expected[name], f"Checksum mismatch {name}")
        lines.append(f"{digest}  ./{name}\n")
        if name.endswith(".tar.gz"):
            kind = name[:-7]
            archive(path, kind, extract / kind if extract else None, data, fingerprints)
        elif name.endswith((".jpg", ".png", ".ttf")):
            magic = {".jpg": b"\xff\xd8\xff", ".png": b"\x89PNG\r\n\x1a\n", ".ttf": b"\0\1\0\0"}
            check(data.startswith(magic[path.suffix]), f"Invalid file header {name}")
            check(b"PRIVATE KEY-----" not in data, f"Private key in {name}")
        else:
            scan(data, name)
            if name.endswith(".zshrc"):
                check(not re.search(rb"(?mi)^\s*alias\s+.*(?:-javaagent:|--password|PwnHub/|bwapp-)", data), "Review machine-specific shell alias")
            if name.endswith(".xml"):
                ET.fromstring(data)
            if name.endswith("xfce4-desktop.xml"):
                check(b'@HOME@/Pictures/mountain.png' in data, "Unexpected desktop wallpaper")
            if name == "slick-greeter.conf":
                check_greeter(data)
    if sanitize:
        with sums.open("x") as f:
            f.writelines(lines)
    print(f"Checked {len(names)} files and {len(ASSETS)} archives.")
    return manifest("".join(lines))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--sanitize", action="store_true", help="Only for a fresh .collect.* staging tree")
    args = parser.parse_args()
    try:
        verify(args.root, args.sanitize)
    except (OSError, ValueError, ET.ParseError, tarfile.TarError) as error:
        parser.error(str(error))
