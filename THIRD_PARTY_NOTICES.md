# Third-party notices

The [project MIT license](LICENSE) covers original code, documentation and the two original palettes below.
The snapshot is a collection with separate terms.
A matching file identifies a source candidate. It does not establish clearance for
every constituent work. See [asset provenance](docs/assets.json) for references,
[checksums](snapshot/SHA256SUMS) for individual files and
[source and build information](docs/sources.md) for reproduction.

## Desktop

- **Gruvbox Dark GTK** in `themes.tar.gz` matches content from
  [Fausto Korpsvart’s GPL-3.0 project](https://github.com/Fausto-Korpsvart/Gruvbox-GTK-Theme).
  Its Metacity metadata credits vinceliucie and fkorpsvart. Of 349 regular files,
  342 match directly and the index and six stylesheets were reproduced from
  the pinned source. The Gruvbox palette is by [Pavel Pertsev](https://github.com/morhetz/gruvbox).
- **GruvTahoe** by [mimisco-git](https://github.com/mimisco-git/GruvTahoe),
  based on MacTahoe-Dark with the Gruvbox palette, GPL-3.0. Only the XFWM4
  subset is used. All 50 regular files matched at their paths.
- **Gruvbox Plus Dark** by [Sylwia Ptasinska and contributors](https://github.com/SylEleuth/gruvbox-plus-icon-pack),
  GPL-3.0 with additional inherited notices. All 48,036 files and links matched
  at their paths. Preserve the bundled index.theme and [upstream credits](licenses/Gruvbox-Plus.md)
  for Suru, Suru++, Tela, Papirus, Numix, La Capitaine and One Dark.
  The index calls the emoji source “Twenoji” and cites MIT. Treat derived
  graphics as [Twemoji](https://github.com/twitter/twemoji) artwork by Twitter,
  Inc. and contributors, [CC BY 4.0](licenses/CC-BY-4.0.txt). MIT covers their code.
  The icon pack adapts upstream designs to the Gruvbox palette. Nitro-Gruvbox
  selects the Dark variant without changing its files. Exact inherited emoji
  revisions and individual changes are not identified by the pack. Preserve
  attribution and review brand marks separately. The calendar and mesh SVGs
  include scripts and should not be embedded directly on a website.
- **Bibata** © 2017–2022 Abdulkaiz Khatri, [GPL-3.0](https://github.com/ful1e5/Bibata_Cursor).
  Installed via Kali's bibata-cursor-theme. The earlier archive matched all 348
  regular files from 2.0.6-1. The new snapshot omits the compiled collection.

## Fonts and shell

- [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) © 2020 The JetBrains
  Mono Project Authors. Standard fonts come from fonts-jetbrains-mono. Patched
  fonts retain the [SIL Open Font License 1.1](snapshot/home/.local/share/fonts/JetBrainsMono/OFL.txt).
  The accompanying [Debian notice](snapshot/home/.local/share/fonts/JetBrainsMono/copyright)
  also covers upstream source under [Apache 2.0](licenses/Apache-2.0.txt).
- [Nerd Fonts 3.5.1](https://github.com/ryanoasis/nerd-fonts/releases/tag/v3.5.1)
  by Ryan L McIntyre and contributors. The 48 unmodified patched fonts match
  the JetBrainsMono release archive. See [upstream licensing](licenses/Nerd-Fonts.md).
  Keep the OFL notices with the binaries and the separate
  [glyph notices](licenses/Glyphs.md) for all 14 credited input groups.
- [Powerlevel10k](https://github.com/romkatv/powerlevel10k) and the derived
  rainbow prompt configuration credit Robby Russell and contributors, Ben Hilburn,
  Roman Perepelitsa and contributors under [MIT](licenses/Powerlevel10k-MIT.txt).
  The Git archive contains the matching source and license, including
  [Gitstatus](https://github.com/romkatv/gitstatus) under GPL-3.0-or-later.
  Its optional first-run binary download is separate.
- The modified Zsh startup file derives from [Kali defaults](https://gitlab.com/kalilinux/packages/kali-defaults),
  © 2012–2013 Kali Linux, GPL-2.0-or-later. Local changes include Powerlevel10k
  setup and guarding optional Go configuration. Preserve the shell source and
  [Kali package copyright](licenses/Kali-defaults.txt).

License texts include [GPL v2](licenses/GPL-2.txt) and [GPL v3](licenses/GPL-3.txt).
Retain applicable notices and provide corresponding source, including relevant
build inputs and instructions, for distributed GPL components.

## Mountain artwork

[Mountain](snapshot/home/Pictures/mountain.png) by [KavanSoni07](https://github.com/KavanSoni07),
generated with ChatGPT as reported by the maintainer. Distributed unchanged for
the desktop and Slick Greeter under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
to the extent KavanSoni07 holds the applicable rights. Credit KavanSoni07, link
the source and license, and identify changes. See the [license text](licenses/CC-BY-4.0.txt).
This grant does not cover third-party rights or imply endorsement.

## Original palettes

Nitro-Gruvbox created the QTerminal `Gruvbox Dark.colorscheme` and Qt6ct
`Gruvbox-Dark.conf` configurations under [MIT](LICENSE) using the documented
[Gruvbox colors](https://github.com/morhetz/gruvbox/blob/master/colors/gruvbox.vim)
by Pavel Pertsev (morhetz). QTerminal uses the neutral and bright ANSI colors,
with neutral colors for faint text. Qt6ct uses the dark background steps, light
text, bright blue selection and gray disabled text. Black is used for shadows.
The files were generated from color assignments and compared with the preview
for display equivalence. Earlier palette files are excluded.
