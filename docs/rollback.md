# Rollback and recovery

Stay on the console if an operation fails. Do not start the graphical session
while a file transaction is incomplete. If setup stopped before any file
transaction, correct the error or return to login with `sudo systemctl start lightdm`
if LightDM was previously running. APT changes may remain.

## Inspect status

```bash
ls -lt "$HOME/.local/state/nitrogod"
cat "$HOME"/.local/state/nitrogod/restore.*/status
loginctl list-sessions
pgrep -a -u "$(id -u)" -x xfce4-session
pgrep -a -u "$(id -u)" -x xfconfd
```

Save work, log out of graphical sessions and sign in directly on a local text
console as the original desktop user. In VMware, `sudo chvt 3` switches consoles
but leaves XFCE running. Other graphical users must log out themselves.

Interactive rollback asks before stopping LightDM and separately before sending
TERM to your own lingering xfconfd. Decline if you have unsaved work. No
logind session is forcibly terminated. If LightDM was stopped and you cancel,
check the transaction status before returning to graphical login.

## Undo

An installed run is active. A reverted run needs no further undo. For installing
or rolling back, finish recovery before another install. Use the newest active ID.

```bash
./restore.sh --rollback restore.abc12345
```

A failed restore attempts rollback when desktop activity permits. If an ID or
journal is missing, permissions are wrong, or a conflict is reported, preserve
all versions. Inspect both locations and recover from the VM snapshot if needed.
Do not edit a marker to bypass validation.

- User files and journal live under `~/.local/state/nitrogod/ID`.
- System files live under `/var/backups/nitrogod-ID`.
- Old slots retain originals. Replaced slots retain installed files including edits.
  Files originally absent move out of service. Keep both backup trees intact.
- Layouts 2 and 3 require root receipts for shared targets. Layout 3 manages
  the new login background and one desktop wallpaper. Layouts 1 and 2 still
  restore their original image paths. Layout 1 also tracks packaged cursor
  paths and predates receipts. Use this version to undo layout 3 installs.
- Renames require the backup and destination on the same filesystem. Separate
  mounts can block rollback. Empty directories, caches and package changes may remain.

Once files are consistent, run `sudo systemctl start lightdm` if desired.

## Closing X11 session

An inactive X11 record with `State=closing` and `Active=no` can outlive the
desktop. Rollback waits about 30 seconds for logind to remove it. It cannot
move files while the record remains. Check the ID shown in the error, replacing
`ID` below with the **session** ID, distinct from the rollback ID.

```bash
loginctl show-session ID -p User -p Type -p State -p Active
```

Retry the same rollback command after the record disappears. If it persists,
use a one-time text boot on a machine with GRUB. Save work first and coordinate
with all users before rebooting. Do not force-kill sessions or edit the journal.

1. Reboot manually. At GRUB, highlight the normal Kali entry and press **e**.
2. Append a space and `systemd.unit=multi-user.target` to the line starting
   with `linux`. Press **Ctrl+X** or **F10** to boot once. Do not save changes
   to GRUB configuration or use `systemctl set-default`.
3. Sign in as the original desktop user, return to the checkout and run
   `./restore.sh --rollback restore.abc12345` with your original rollback ID.
4. Confirm the status is `reverted`. Reboot manually to use the existing default
   target, or start LightDM if desired. The GRUB edit lasts for one boot only.

If boot editing is unavailable or a check still fails, preserve the backups and
use the disposable VM snapshot for recovery.
