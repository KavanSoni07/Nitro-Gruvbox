"""Simulate setup with all external commands and terminal input replaced."""
import subprocess
import unittest
from unittest.mock import MagicMock, patch

import desktop as d


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.active = self.session = True
        self.daemon = self.stuck = self.foreign = False
        self.actions = []
        self.closing = False
        self.flags = "State=closing\nActive=no"
        self.tty = "tty3"
        for target, options in [
            ("desktop.subprocess.Popen", dict(side_effect=self.child_process)),
            ("desktop.capabilities", {}),
            ("desktop.output", dict(side_effect=self.output)),
            ("desktop.subprocess.run", dict(side_effect=self.run_command)),
            ("desktop.os.getuid", dict(return_value=1000)),
            ("desktop.os.geteuid", dict(return_value=1000)),
            ("desktop.os.ttyname", dict(return_value="/dev/tty3")),
            ("desktop.sys.stdin.isatty", dict(return_value=True)),
            ("desktop.time.sleep", {}),
            ("builtins.print", {}),
            ("builtins.input", dict(return_value="y")),
        ]:
            mock = patch(target, **options)
            self.addCleanup(mock.stop)
            self.answer = mock.start()

    def child_process(self, cmd, **kwargs):
        self.assertEqual(kwargs["pass_fds"], (8, 9))
        self.actions.append(cmd)
        if cmd == ["./install.sh"]:
            self.active = self.session = True
        process = MagicMock()
        process.__enter__.return_value.wait.return_value = 0
        return process

    def output(self, cmd, action, *args):
        if cmd == "systemctl":
            return "active" if self.active else "inactive"
        if action == "list-sessions":
            return "1" if self.session or self.foreign or self.closing else ""
        if args[0] == "self":
            return f"User={d.UID}\nType=tty\nTTY={self.tty}\nService=login"
        uid = str(int(d.UID) + 1) if self.foreign else d.UID
        flags = self.flags if self.closing else "State=active\nActive=yes"
        return f"User={uid}\nType=x11\nClass=user\nService=lightdm\n{flags}"

    def run_command(self, cmd, **kwargs):
        if cmd[0] == "pgrep":
            present = self.daemon if cmd[-1] == "xfconfd" else self.session
            return subprocess.CompletedProcess(cmd, 0 if present else 1)
        self.actions.append(cmd)
        if cmd[-2:] == ["stop", "lightdm"]:
            self.active = self.session = False
            self.daemon = True
        if cmd[0] == "pkill":
            self.daemon = self.stuck
        return subprocess.CompletedProcess(cmd, 0)

    def test_restart_after_apt(self):
        d.setup()
        stop = ["sudo", "-n", "--", "systemctl", "stop", "lightdm"]
        term = ["pkill", "-TERM", "-u", d.UID, "-x", "xfconfd"]
        phase = [["sudo", "-v"], stop, term]
        self.assertEqual(self.actions, [["./restore.sh", "--check"]] + phase +
                         [["./install.sh"]] + phase + [["./restore.sh", "--system"]])
        self.assertEqual(self.answer.call_count, 4)

    def test_decline_after_apt(self):
        self.answer.side_effect = ["y", "y", "n"]
        with self.assertRaisesRegex(ValueError, "Cancelled"):
            d.setup()
        self.assertEqual(self.actions[-1], ["./install.sh"])

    def test_foreign_login_during_confirmation(self):
        def login(prompt):
            self.foreign = True
            return "y"
        self.answer.side_effect = login
        with self.assertRaisesRegex(ValueError, "Another account"):
            d.quiet_desktop()
        self.assertEqual(self.actions, [["sudo", "-v"]])

    def test_lingering_daemon_refusal(self):
        self.session = self.active = False
        self.daemon = True
        self.answer.return_value = "n"
        with self.assertRaisesRegex(ValueError, "Cancelled"):
            d.quiet_desktop()
        self.assertFalse(self.actions)
        with self.assertRaisesRegex(ValueError, "xfconfd"):
            d.verify_idle(True)

    def test_daemon_timeout(self):
        self.stuck = True
        with self.assertRaisesRegex(ValueError, "xfconfd"):
            d.setup()
        self.assertEqual(self.actions[-1][0], "pkill")

    def test_no_session(self):
        self.session = self.active = False
        d.quiet_desktop()
        self.assertFalse(self.actions)
        self.answer.assert_not_called()

    def test_pgrep_error(self):
        with patch("desktop.subprocess.run", return_value=subprocess.CompletedProcess([], 2)):
            with self.assertRaisesRegex(ValueError, "pgrep"):
                d.verify_idle(True)

    def test_still_running_after_stop(self):
        with patch("desktop.blockers", return_value=["xfce4-session"]):
            with self.assertRaisesRegex(ValueError, "did not fully exit"):
                d.setup()
        self.assertEqual(self.actions[-1][-2:], ["stop", "lightdm"])

    def test_session_inspection_failure(self):
        with patch("desktop.output", side_effect=["1", "Class=user"]):
            with self.assertRaisesRegex(ValueError, "Cannot identify"):
                d.setup()
        self.assertFalse(self.actions)

    def test_root_and_terminal(self):
        with patch("desktop.os.geteuid", return_value=0):
            with self.assertRaisesRegex(ValueError, "without sudo"):
                d.setup()
        with patch("desktop.os.ttyname", return_value="/dev/pts/3"):
            with self.assertRaisesRegex(ValueError, "text console"):
                d.setup()
        self.assertFalse(self.actions)

    def test_rollback_after_lightdm_and_closing_session(self):
        self.closing = True
        with patch("desktop.time.sleep", side_effect=lambda _: setattr(self, "closing", False)):
            d.prepare_rollback()
        self.assertEqual(self.actions, [["sudo", "-v"],
                                       ["sudo", "-n", "--", "systemctl", "stop", "lightdm"],
                                       ["pkill", "-TERM", "-u", d.UID, "-x", "xfconfd"]])
        self.assertEqual(self.answer.call_count, 2)

    def test_stopped_lightdm_stale_x11(self):
        self.active = self.session = False
        self.closing = True
        with self.assertRaisesRegex(ValueError, "systemd.unit=multi-user.target"):
            d.prepare_rollback()
        self.assertFalse(self.actions)
        self.answer.assert_not_called()
        with self.assertRaisesRegex(ValueError, "x11 session"):
            d.verify_idle(True)

    def test_closing_foreign_session(self):
        self.foreign = self.closing = True
        with self.assertRaisesRegex(ValueError, "Another account"):
            d.prepare_rollback()
        self.assertFalse(self.actions)

    def test_rollback_refuses_mismatched_tty(self):
        self.tty = "tty4"
        with self.assertRaisesRegex(ValueError, "independent text login"):
            d.prepare_rollback()
        self.assertFalse(self.actions)

    def test_rollback_stop_refused(self):
        self.answer.return_value = "n"
        with self.assertRaisesRegex(ValueError, "Cancelled"):
            d.prepare_rollback()
        self.assertFalse(self.actions)

    def test_closing_does_not_override_active_or_uncertain_state(self):
        self.active = self.session = False
        self.daemon = self.closing = True
        for flags in ("State=closing\nActive=yes", "State=online\nActive=no", "State=closing"):
            self.flags = flags
            with self.assertRaisesRegex(ValueError, "Log out"):
                d.prepare_rollback()
        self.assertFalse(self.actions)

    def test_new_login_during_wait(self):
        self.active = self.session = False
        self.closing = True
        with patch("desktop.time.sleep", side_effect=lambda _: setattr(self, "foreign", True)):
            with self.assertRaisesRegex(ValueError, "Another account"):
                d.prepare_rollback()
        self.assertFalse(self.actions)

    def test_session_disappears_during_inspection(self):
        failure = subprocess.CalledProcessError(
            1, "loginctl", stderr="Failed to get path for session '1': No session '1' known")
        with patch("desktop.output", side_effect=["1", failure, ""]):
            self.assertEqual(d.sessions(True, closing=[]), [])
        with patch("desktop.output", side_effect=["1", failure, "1"]):
            with self.assertRaises(subprocess.CalledProcessError):
                d.sessions(True, closing=[])

    def test_setup_disappearing_session_keeps_other_blockers(self):
        failure = subprocess.CalledProcessError(
            1, "loginctl", stderr="Failed to get path for session '2': No session '2' known")
        active = f"User={d.UID}\nType=x11\nClass=user\nService=lightdm"
        with patch("desktop.output", side_effect=["2\n3", failure, "3", active]):
            self.assertEqual(d.sessions(True), ["x11 session 3"])

    def test_setup_disappearance_requires_successful_recheck(self):
        failure = subprocess.CalledProcessError(
            1, "loginctl", stderr="Failed to get path for session '2': No session '2' known")
        for result in ("2", subprocess.CalledProcessError(1, "list-sessions")):
            with patch("desktop.output", side_effect=["2", failure, result]):
                with self.assertRaises(subprocess.CalledProcessError):
                    d.sessions(True)

    def test_unexpected_inspection_error_is_fatal(self):
        failure = subprocess.CalledProcessError(1, "loginctl", stderr="Access denied")
        for closing in (None, []):
            with patch("desktop.output", side_effect=["2", failure, ""]):
                with self.assertRaises(subprocess.CalledProcessError):
                    d.sessions(True, closing=closing)
