# Changelog

## v1.0.0 — unreleased

- Renamed the project Nitro-Gruvbox while keeping legacy rollback paths.
- Added TTY setup with session checks before and after APT, confirmation
  prompts, coordinated locks and recovery guidance.
- Added verified staging, per-slot system receipts and journal validation.
- Kept 48 patched fonts and moved standard fonts and Bibata to Kali packages.
- Added licensing records, contributor guidance and isolated validation tests.
- Added interactive rollback from a local TTY, separate LightDM and xfconfd
  approvals, a bounded wait for closing X11 sessions and one-boot recovery guidance.
- Excluded four unverified images after preview v2. Reused the verified mountain
  file for Slick Greeter and retained older wallpaper paths for rollback only.
- Documented theme build sources and inherited glyph notices.

- Recorded the maintainer’s CC BY 4.0 grant for Mountain and rebuilt the
  QTerminal and Qt6ct palettes from documented Gruvbox colors.

### Preview v2 validation on Kali XFCE VMware

- Preview v2 passed 44 regression tests, 74 snapshot checksums and three archive checks.
- All five setup stages completed in one run on a fresh official image. All four
  tested font families matched. Desktop, terminal and login styling passed visual review.
- Automatic rollback from TTY3 handled LightDM and xfconfd with approval. The
  journal reached `reverted`, and the default Kali desktop appearance returned
  without manual process termination, a text-only reboot or a boot target change.
- Exact file contents, ownership and permissions were outside this visual check.
  See the [VM test record](docs/testing.md) for scope and remaining checks.
