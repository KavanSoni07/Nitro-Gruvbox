# Kali VMware test results

## Current publication candidate

On disposable Kali VMware, the final preview stopped at stage 2/5 on the
first attempt when session 2 disappeared after LightDM stopped. Installation
succeeded on retry. The maintainer visually confirmed the desktop, mountain
login wallpaper, QTerminal, Qt6ct, Powerlevel10k and rollback. This does not
verify exact file contents, ownership or modes.

The shared session check now confirms a missing session with a fresh listing.
On the patched candidate, all 50 regression tests passed, all 70 snapshot
checksums matched and all three archives passed verification. The maintainer
confirmed successful installation and verified the desktop and login appearance
in VMware. Automatic rollback `restore.uuvxnr9z` succeeded and visually restored
the original Kali desktop and terminal. Exact file contents, ownership and
permissions were not independently compared.

Cross-version
rollback from a v2 journal and unrelated picture preservation remain unverified.

## v1.0.0 preparation — preview v2

The maintainer tested preview v2 on a disposable VM using a fresh official Kali
XFCE VMware image. The candidate passed 44 automated regression tests, all 74
snapshot checksums and validation of all three bundled archives.

### Installation

One `./setup.sh` run completed all five stages. Setup handled LightDM and
lingering xfconfd automatically with approval. All four required font families
matched exactly. Visual checks covered the desktop, wallpaper, XFCE panel,
terminal and Slick Greeter login screen.

| Component | Confirmed selection |
| --- | --- |
| GTK | Gruvbox-Dark |
| Icons | Gruvbox-Plus-Dark |
| Desktop cursor | Bibata-Modern-Classic |
| Window decorations | GruvTahoe |

### Automatic rollback

From TTY3, the maintainer ran `./restore.sh --rollback restore.168trozj`.
That ID belongs to the test VM. Use the ID printed by your own installation.
Rollback detected the graphical session, requested permission to stop LightDM
and stopped the lingering xfconfd after separate approval. The command finished
without manual process termination, a text-mode reboot or a boot target change.

```text
Reverted restore.168trozj
Finished. Log in to XFCE when ready.
```

The maintainer verified the journal status as `reverted`. The original Kali
desktop appearance, wallpaper, panel and desktop icons returned.

### Scope and remaining checks

The VM run confirmed visual restoration and journal completion. No before-and-after
comparison established byte-for-byte file contents, ownership or permission modes.
Snapshot checksums verify installer inputs. APT changes remain outside rollback.

An earlier preview needed a text-only boot after logind retained a closing X11
session. V2 completed without that workaround. The successful run does not show
whether the closing-session timeout was exercised. Automated tests cover a session
that clears and one that persists. For a persistent record on a VM, confirm no
files move and follow the [one-boot recovery guide](rollback.md#closing-x11-session).

## Disposable VM release checklist

Use an official Kali XFCE VMware image and record image date, versions and screen
layout. Take a VM snapshot. Use the candidate files being reviewed. An unpushed
checkout differs from GitHub.

1. Start as `kali`. Record SHA-256 hashes for regular files, numeric owners and groups,
   permission modes, link targets and absent paths before installation.
   Include a test file in an existing managed directory and an absent target.
2. Use `sudo chvt 3`, sign in and run `./restore.sh --check`, then `./setup.sh` once.
   Record the ID. Expect consent before LightDM stops and a new session check
   after APT. Test a refusal separately. Confirm the installer never reboots.
3. Start LightDM after success. Check login image, Bibata Original Classic,
   GruvTahoe decorations, panel fonts, wallpaper, Bibata Modern Classic,
   Qt6ct, QTerminal glyphs and Powerlevel10k. Test a second display and workspaces.
4. Edit a restored file. Log out and [roll back](rollback.md). Before graphical login,
   compare hashes, absent paths, ownership, modes and links with the baseline.
   Check the edited version survived
   in a replaced slot and the status reads reverted. Test legacy recovery separately.
5. Reset the VM between negative tests. Exercise failed APT, sudo refusal,
   a daemon that persists, another logged-in user, simultaneous setup,
   interrupted file moves, a second install, newest-first undo and limited disk.
6. Repeat as a different normal user. Test fresh login with limited network.
   Record failures and do not claim support until the scenario succeeds.

## Local checks without installing

```bash
for script in *.sh; do bash -n "$script" || exit 1; done
shellcheck -x *.sh
python3 -B -m unittest discover -s tests -v
./restore.sh --check
(cd snapshot && sha256sum --quiet -c SHA256SUMS && gzip -t ./*.tar.gz)
git diff --check
git diff --cached --check
```

## Maintainer snapshot refresh

Work only in a private checkout on the intended source desktop. Keep a separate
recovery copy before running `./backup.sh`. It replaces the checkout snapshot
after validation. It reads shell startup, shortcuts and desktop settings that can
contain personal data. The sanitizer is intentionally limited. Review every diff,
inspect archives, recheck asset provenance and run independent secret scanning.
Never stage an entire refreshed checkout blindly. Checksum updates alone do not
authorize new content.
