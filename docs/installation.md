# Installation notes

Use a trusted checkout on a filesystem that supports links and executable bits.
Avoid shared writable folders, custom XDG paths and nested checkouts inside managed
targets. The installer uses standard home paths and retains legacy `nitrogod`
backup and helper names for compatibility. The repository directory can have any name.

## Before starting

- Take a VM snapshot and reserve several GB for staging, packages, backups and fonts.
- Use a normal sudo-capable account. Setup needs a real Linux virtual console.
  VMware users can run `sudo chvt 3` inside the guest. This switches consoles
  without logging out. At the login prompt, the password is invisible while typed.
- Use Bash, Git, Python 3.11+, GNU tar, gzip, procps, util-linux, systemd-logind,
  APT and GNU coreutils with `mv --no-copy`. Keep /run/lock available.
- Check `./restore.sh --check` and inspect [packages](../packages.txt). The XFCE
  metapackage can install additional software. Package scripts can restart services.
  Coordinate with all users and keep other graphical logins closed for the whole run.

## How setup works

`setup.sh` runs `desktop.py`. It checks session ownership and asks before stopping
LightDM or sending TERM to your lingering xfconfd. It repeats the checks after
`install.sh` installs packages. If desktop activity persists, investigate instead of
forcing termination. `lock.sh` coordinates participating commands across checkouts.

`restore.sh` launches `review.py` for validation or `restore.py` for installation
and rollback. `integrity.py` checks staged copies and `journal.py` checks rollback
records. Privileged operations cover APT, stopping LightDM and approved shared
assets. Standalone installs leave desktop processes alone. Explicit rollback uses the
[interactive cleanup and recovery checks](rollback.md). Install dependencies
first, including fonts-jetbrains-mono and bibata-cursor-theme. Zsh remains an
account preference. Powerlevel10k may download Gitstatus at first launch.

Setup manages shell startup, XFCE, selected Qt and terminal preferences, Fastfetch,
the mountain wallpaper, theme, icon, prompt and font directories, and optionally shared
themes, fonts, icons, background and LightDM settings. Entire managed directories
can be replaced, including ~/powerlevel10k. Preserve custom files separately.

## Troubleshooting

- Check `fc-match 'JetBrainsMonoNL Nerd Font Mono'`, `fc-match 'JetBrains Mono NL'`
  and `fc-cache -f` after login. Verify Zsh and `echo "$QT_QPA_PLATFORMTHEME"`.
- The first-login wallpaper helper uses xrandr and existing XFCE workspace image
  keys. It creates workspace 0 keys on screen 0 for active connectors. For a late
  display, run `python3 ~/.local/lib/nitrogod/wallpaper.py` in XFCE. Check
  `xrandr --query` and `xfconf-query -c xfce4-desktop -l` for custom layouts.
- Slick Greeter requires LightDM. Check existing overrides in /etc/lightdm and
  file readability. User-installed fonts or cursors can override package defaults.
- Local checksums detect damage. Someone who replaces the checkout can also
  replace its verification scripts. Verify the source before granting sudo.
