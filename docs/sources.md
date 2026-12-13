# Source and artwork records

Use the [manifest](assets.json) for exact snapshot digests, [notices](../THIRD_PARTY_NOTICES.md)
for licensing and the following source references for the distributed subsets.
Keep equivalent access to the exact build sources alongside binary releases.
Before publication, verify that pinned sources are available to recipients and
arrange a durable mirror if needed. A mutable upstream branch is insufficient.

## Gruvbox Dark

[Source and build scripts](https://github.com/Fausto-Korpsvart/Gruvbox-GTK-Theme/tree/578cd220b5ff6e86b078a6111d26bb20ec8c733f/themes)
include `install.sh`, `gtkrc.sh`, SCSS, artwork and theme templates. The
non-HiDPI Gruvbox-Dark subset is inside `snapshot/themes.tar.gz`. Of 349 regular
files, 342 matched the source tree by content. The other seven were reproduced
byte for byte. This identifies a matching build source, not the original install date.

For the six generated stylesheets use a scratch copy of that revision's
`themes/` directory with sassc and libsass 3.6.5+20231221. These commands
use the default palette, normal size and buttons, and GNOME Shell 48 widgets.
They only generate comparison files in the scratch copy.

```bash
mkdir -p check/gtk-3.0 check/gtk-4.0 check/cinnamon check/gnome-shell
cp src/sass/_tweaks.scss src/sass/_tweaks-temp.scss
sed '/widgets/s/40-0/48-0/' src/sass/gnome-shell/_common.scss > src/sass/gnome-shell/_common-temp.scss
for part in gtk-3.0/gtk gtk-4.0/gtk cinnamon/cinnamon gnome-shell/gnome-shell; do
    sassc -M -t expanded "src/main/$part-Dark.scss" > "check/$part.css"
done
for version in 3.0 4.0; do
    cp "check/gtk-$version/gtk.css" "check/gtk-$version/gtk-dark.css"
done
```

The seventh file is the index emitted by
[install.sh lines 107–118](https://github.com/Fausto-Korpsvart/Gruvbox-GTK-Theme/blob/578cd220b5ff6e86b078a6111d26bb20ec8c733f/themes/install.sh#L107-L118).
Use Gruvbox as the base name, -Dark as the color suffix and empty theme,
size and contrast suffixes. Keep the separate GruvTahoe decorations intact.

## Other corresponding sources

- [GruvTahoe XFWM4](https://github.com/mimisco-git/GruvTahoe/tree/7347191ff1c7e8abb926ab1cf277fc06c0a17597/xfwm4).
  The 50 regular files in this subset matched their upstream paths.
- [Gruvbox Plus Dark](https://github.com/SylEleuth/gruvbox-plus-icon-pack/tree/3676f1f01479301a0aa424624b1ea62798fcf235/Gruvbox-Plus-Dark).
  The archive includes editable SVGs and the original theme index. All 48,036
  files and links matched upstream paths and contents or link targets. Preserve
  the [upstream credits](../licenses/Gruvbox-Plus.md) and index when unpacking.
- [Nerd Fonts v3.5.1](https://github.com/ryanoasis/nerd-fonts/tree/v3.5.1)
  supplies the patcher and glyphs. The 48 selected binaries matched the
  [JetBrainsMono release](https://github.com/ryanoasis/nerd-fonts/releases/download/v3.5.1/JetBrainsMono.tar.xz).
  See the [glyph versions, credits and licenses](../licenses/Glyphs.md).
- [Powerlevel10k](https://github.com/romkatv/powerlevel10k/tree/00919c410b0b831044202028b0d77caa1a3a2f5a)
  includes Gitstatus source, build instructions and licenses in the archive.
- [Kali defaults](https://gitlab.com/kalilinux/packages/kali-defaults)
  version 2026.3.2 supplied the Zsh skeleton. Its complete text is embedded in
  `snapshot/home/.zshrc` with attribution, prompt and optional Go additions.
  See [Kali package notices](../licenses/Kali-defaults.txt).

## Desktop and login artwork

The desktop uses `snapshot/home/Pictures/mountain.png`. The same verified
bytes are copied to `/usr/share/backgrounds/nitro-gruvbox-login.png` for
Slick Greeter. The greeter never needs access to a user's home directory.

To supply **separate approved artwork**, review the PNG, its metadata, source
and redistribution permission. Put it at `snapshot/nitro-gruvbox-login.png`,
set `LOGIN_SOURCE = LOGIN_IMAGE` in `review.py`, and allowlist that exact path.
Add its digest to `snapshot/SHA256SUMS` and a matching source, permission
and digest record to `docs/assets.json`. Update the notices and the uses of
mountain.png. The destination, sudo targets and greeter settings stay fixed.
Run the [checks](testing.md) and test login and rollback in a disposable VM.

Do not add unreviewed wallpapers through a snapshot refresh. Old image names
appear in compatibility code only so previous installs can be undone.
