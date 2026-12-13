# Nitro-Gruvbox

![Kali Linux](https://img.shields.io/badge/Kali_Linux-367BF0?logo=kalilinux&logoColor=white)
![XFCE](https://img.shields.io/badge/XFCE-X11-285577?logo=xfce&logoColor=white)
![Bash](https://img.shields.io/badge/Bash-282828?logo=gnubash&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11%2B-d79921?logo=python&logoColor=white)

A minimal, macOS-inspired Gruvbox desktop customization for Kali Linux XFCE.

> **v1.0.0 candidate · Private review.** Start with a disposable VM. Setup
> replaces selected settings and installs packages. Save your work and take a
> VM snapshot first.

## Desktop preview

[Desktop, terminal and login screenshots](assets/screenshots/README.md) are pending.

- Gruvbox Dark, GruvTahoe window controls, a compact panel and Gruvbox Plus icons
- QTerminal, Qt6ct, JetBrains Mono Nerd Fonts, Zsh and Powerlevel10k
- Bibata cursors and a mountain background shared by XFCE and Slick Greeter
- Interactive installation, automatic configuration backups and rollback IDs

## Install

Use Kali Rolling with XFCE on X11, LightDM, a normal sudo-capable account,
Git, Bash, Python 3.11+, systemd-logind and recent GNU coreutils. Allow several
GB of space, network access and a standard Linux home directory. Keep other
graphical users logged out. See [requirements and troubleshooting](docs/installation.md).

1. Use the reviewed candidate. Until publication, a clone may contain an older
   version. Once the approved release is available, clone it outside managed folders.

   ```bash
   git clone --branch v1.0.0 https://github.com/KavanSoni07/Nitro-Gruvbox.git
   ```

2. Press **Ctrl+Alt+F3**. If VMware captures the shortcut, run this in Kali instead.

   ```bash
   sudo chvt 3
   ```

3. Sign in on console 3 as your desktop user. Review the scripts, then run setup
   **without sudo**.

   ```bash
   cd ~/Nitro-Gruvbox
   ./restore.sh --check
   ./setup.sh
   ```

4. Switching consoles leaves XFCE running. Approving a LightDM stop closes
   graphical sessions. Review each prompt, choose LightDM if asked and **save
   the rollback ID**. After success, run `sudo systemctl start lightdm`.

## Roll back

Save your work, sign in on a text console as the same user and substitute the
newest active installation ID for the example below.

```bash
ls -lt "$HOME/.local/state/nitrogod"
cd ~/Nitro-Gruvbox
./restore.sh --rollback restore.abc12345
```

Rollback asks before stopping LightDM or your lingering xfconfd. It leaves APT
changes in place and never reboots or changes the default boot target. If a
closing session persists or a transaction fails, consult [recovery](docs/rollback.md)
before restarting LightDM.

## Other commands

| Command | Purpose |
| --- | --- |
| `./install.sh` | Install dependencies only |
| `./restore.sh` | Restore user settings after dependencies are installed |
| `./restore.sh --system` | Include shared assets and the login screen |
| `./backup.sh` | Maintainers only. Refresh the snapshot from a private desktop |

## Test coverage

Preview v2 completed setup and automatic rollback on a fresh official Kali
XFCE VMware image. Visual appearance and journal status were verified. Exact
file, owner and permission comparisons and a VM retest of the palettes and new login
background remain pending. Wayland and other distributions are unsupported.
See [results and test checklist](docs/testing.md).

## Credits and licensing

Thanks to Kali, XFCE, Gruvbox, GruvTahoe, Gruvbox Plus, Bibata, JetBrains Mono,
Nerd Fonts and Powerlevel10k contributors. [MIT](LICENSE) covers original code, documentation and palettes.
The ChatGPT-generated [mountain artwork](snapshot/home/Pictures/mountain.png) is
[CC BY 4.0](licenses/CC-BY-4.0.txt) to the extent of KavanSoni07’s rights. See [third-party notices](THIRD_PARTY_NOTICES.md) and
[source records](docs/sources.md) for separate terms and credits.
