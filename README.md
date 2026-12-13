# Nitro-Gruvbox

[![Release](https://img.shields.io/github/v/release/KavanSoni07/Nitro-Gruvbox?color=b8bb26&labelColor=282828)](https://github.com/KavanSoni07/Nitro-Gruvbox/releases/latest)
[![License for original code](https://img.shields.io/badge/license-MIT-fabd2f?labelColor=282828)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/KavanSoni07/Nitro-Gruvbox?color=fe8019&labelColor=282828)](https://github.com/KavanSoni07/Nitro-Gruvbox/stargazers)
[![GitHub Actions](https://img.shields.io/github/actions/workflow/status/KavanSoni07/Nitro-Gruvbox/validation.yml?branch=main&label=CI&labelColor=282828&color=83a598)](https://github.com/KavanSoni07/Nitro-Gruvbox/actions/workflows/validation.yml)
[![v1.0.0 regression tests](https://img.shields.io/badge/regression%20tests-50%2F50-b8bb26?labelColor=282828)](docs/testing.md)

A minimal, macOS-inspired Gruvbox desktop for **Kali Linux XFCE**. One guided setup configures the desktop, terminal and login screen and saves a rollback ID.

**Stable release** · [v1.0.0](https://github.com/KavanSoni07/Nitro-Gruvbox/releases/tag/v1.0.0) · [Install](#install) · [Roll back](#roll-back) · [Test results](docs/testing.md)

<!-- Activate only after all four screenshots pass privacy review.
![XFCE desktop with the Gruvbox panel and mountain wallpaper](assets/screenshots/desktop.png)

| QTerminal | Slick Greeter | Qt6ct |
| :---: | :---: | :---: |
| [![Powerlevel10k and Fastfetch](assets/screenshots/terminal.png)](assets/screenshots/terminal.png) | [![Mountain login screen](assets/screenshots/login-screen.png)](assets/screenshots/login-screen.png) | [![Gruvbox Qt palette](assets/screenshots/qt6ct.png)](assets/screenshots/qt6ct.png) |
-->

## Features

- **Desktop** · Gruvbox Dark, GruvTahoe window controls, Gruvbox Plus icons, Bibata cursors and a compact XFCE panel.
- **Terminal** · QTerminal, JetBrains Mono Nerd Fonts, Zsh, Powerlevel10k and Fastfetch.
- **Appearance** · Matching QTerminal and Qt6ct palettes, with the same mountain wallpaper on XFCE and Slick Greeter.
- **Recovery** · Automatic backups of managed settings and a rollback ID for each installation.

## Requirements

Use **Kali Rolling with XFCE on X11**, LightDM and systemd-logind. Wayland and other distributions are unsupported.

You need a regular account with sudo access, a standard Linux home directory, Git, Bash, Python 3.11+, recent GNU coreutils, internet access and several GB of free space.

## Install

> [!IMPORTANT]
> Setup installs packages and replaces selected settings. Try it in a disposable VM first. Take a snapshot, save your work and have other graphical users log out. Stopping LightDM closes graphical sessions.

1. Download the stable release into your home directory.

   ```bash
   git clone --branch v1.0.0 https://github.com/KavanSoni07/Nitro-Gruvbox.git ~/Nitro-Gruvbox
   ```

2. Press **Ctrl+Alt+F3** to open a text console. If VMware captures the shortcut, run this in Kali instead.

   ```bash
   sudo chvt 3
   ```

3. Sign in as the same user. Review the scripts and run setup **without sudo**.

   ```bash
   cd ~/Nitro-Gruvbox
   ./restore.sh --check && ./setup.sh
   ```

4. Review the prompts, choose LightDM if asked and **save the rollback ID**. After setup succeeds, run `sudo systemctl start lightdm` and sign in to XFCE.

## Roll back

Save your work and return to the text console as the same user. Find your newest active installation ID and replace `restore.abc12345` below.

```bash
ls -lt "$HOME/.local/state/nitrogod"
cd ~/Nitro-Gruvbox
./restore.sh --rollback restore.abc12345 && sudo systemctl start lightdm
```

Rollback leaves installed packages in place. If a session stays in the closing state or rollback fails, follow the [recovery guide](docs/rollback.md) before restarting LightDM.

## Testing and documentation

On a fresh official Kali XFCE VMware image, the maintainer visually verified the mountain wallpaper, login screen, QTerminal and Qt6ct palettes, and Powerlevel10k. After the session detection fix, installation and automatic rollback succeeded. The original Kali desktop and terminal returned.

All **50 regression tests**, **70 snapshot checksums** and **three archives** passed. Exact file contents, ownership and permissions after rollback were not independently compared. Cross-version rollback from preview v2 and preservation of unrelated pictures remain unverified.

[Installation and troubleshooting](docs/installation.md) · [Rollback and recovery](docs/rollback.md) · [Testing and snapshot maintenance](docs/testing.md) · [Security](SECURITY.md)

## Credits and licensing

Thanks to the Kali, XFCE, Gruvbox, GruvTahoe, Gruvbox Plus, Bibata, JetBrains Mono, Nerd Fonts and Powerlevel10k contributors.

The [MIT license](LICENSE) covers original project code, documentation and the two original palettes. The ChatGPT-generated [mountain artwork](snapshot/home/Pictures/mountain.png) is available under [CC BY 4.0](licenses/CC-BY-4.0.txt) to the extent of KavanSoni07’s rights. Bundled third-party works retain their own licenses. See [credits and notices](THIRD_PARTY_NOTICES.md) and [source records](docs/sources.md).
