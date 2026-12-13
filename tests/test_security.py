"""No sudo, real session changes or writes to HOME. All transaction targets are fixtures."""
import io
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import desktop
import integrity
import journal
import restore
import review


class Archives(unittest.TestCase):
    def reject(self, item, extra=None):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as stream:
            for path in review.ASSETS["themes"]:
                stream.addfile(tarfile.TarInfo(path))
            if extra:
                stream.addfile(extra)
            stream.addfile(item)
        with self.assertRaises(ValueError):
            review.archive("memory", "themes", payload=buf.getvalue())

    def test_member_names(self):
        for path in ("/tmp/absolute", "GruvTahoe/../file", review.ASSETS["themes"][0],
                     "GruvTahoe/.ssh/id_rsa"):
            with self.subTest(path=path):
                self.reject(tarfile.TarInfo(path))

    def test_types_and_permissions(self):
        item = tarfile.TarInfo("GruvTahoe/new")
        item.mode = 0o4777
        self.reject(item)
        item.mode = 0o644
        self.reject(item, tarfile.TarInfo("GruvTahoe/new/sub"))
        item.type = tarfile.FIFOTYPE
        self.reject(item)

    def test_links(self):
        item = tarfile.TarInfo("GruvTahoe/link")
        item.type = tarfile.SYMTYPE
        for target in ("link", "../target", "/absolute", "missing"):
            with self.subTest(target=target):
                item.linkname = target
                self.reject(item)

    def test_manifest_repeated_entry(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            review.manifest(("0" * 64 + "  ./a\n") * 2)

    def test_secret_pattern(self):
        with self.assertRaisesRegex(ValueError, "credential"):
            review.scan(b"oauth_token: " + b"example", "fixture")


class Safety(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.addCleanup(os.umask, os.umask(0o077))
        for name, value in (("HOME", self.home), ("USER", ["sample"]), ("SYSTEM", {})):
            mock = patch.object(restore, name, value)
            mock.start()
            self.addCleanup(mock.stop)
        self.save = self.home / "restore.abcdefgh"
        self.save.mkdir()
        self.dest = self.home / "sample"
        self.slot = self.save / "files/sample"
        self.marker = self.save / "journal/user/sample"
        restore.record(self.save / "layout", journal.CURRENT_LAYOUT)
        restore.record(self.save / "status", "installed")
        restore.record(self.marker, "existing")
        self.slot.mkdir(parents=True)
        self.old = self.slot / "old"
        self.old.write_text("before")
        self.dest.write_text("after")

    def validate(self):
        return journal.validate(self.save, False, list(restore.targets(self.save, False)))

    @patch("restore.verify_idle")
    def test_isolated_transaction_and_undo(self, idle):
        save = self.home / "restore.zbcdefgh"
        save.mkdir()
        restore.record(save / "layout", journal.CURRENT_LAYOUT)
        restore.record(save / "status", "installing")
        tree = self.home / "fixture"
        tree.mkdir()
        (tree / "sample").write_text("fixture content")
        restore.install(save, tree, tree, False, {})
        idle.assert_called_once_with(False)
        self.assertEqual(self.dest.read_text(), "fixture content")
        restore.rollback(save, False)
        self.assertEqual(self.dest.read_text(), "after")

    def test_session_timeout_preserves_journal_and_files(self):
        with patch("restore.prepare_rollback", side_effect=ValueError("Still closing")):
            with self.assertRaisesRegex(ValueError, "Still closing"):
                restore.rollback(self.save, False, interactive=True)
        self.assertEqual(journal.state(self.save), "installed")
        self.assertEqual(self.marker.read_text(), "existing")
        self.assertEqual(self.old.read_text(), "before")
        self.assertEqual(self.dest.read_text(), "after")

    def test_changed_journal_after_interactive_cleanup(self):
        with patch("restore.prepare_rollback", side_effect=lambda: self.marker.write_text("absent")):
            with self.assertRaisesRegex(ValueError, "journal changed"):
                restore.rollback(self.save, False, interactive=True)
        self.assertEqual(journal.state(self.save), "installed")
        self.assertEqual(self.dest.read_text(), "after")

    def test_fixture_undo_preserves_edits(self):
        restore.rollback(self.save, False)
        self.assertEqual(self.dest.read_text(), "before")
        self.assertEqual((self.slot / "replaced").read_text(), "after")
        self.assertEqual(journal.state(self.save), "reverted")

    def test_interrupted_undo(self):
        restore.record(self.save / "status", "rolling back")
        self.dest.rename(self.slot / "replaced")
        restore.rollback(self.save, False)
        self.assertEqual(self.dest.read_text(), "before")

    def test_absent_original(self):
        self.old.unlink()
        restore.record(self.marker, "absent")
        restore.rollback(self.save, False)
        self.assertFalse(self.dest.exists())
        self.assertEqual((self.slot / "replaced").read_text(), "after")

    def test_missing_original(self):
        self.old.unlink()
        with self.assertRaisesRegex(ValueError, "Missing original"):
            restore.rollback(self.save, False)
        self.assertEqual(self.dest.read_text(), "after")

    def test_legacy_targets(self):
        self.assertFalse(any("Bibata" in t[3] for t in restore.targets(self.save, True)))
        (self.save / "layout").unlink()
        self.assertEqual(sum("Bibata" in t[3] for t in restore.targets(self.save, True)), 12)

    def test_invalid_and_missing_marker(self):
        self.marker.write_text("bogus")
        with self.assertRaisesRegex(ValueError, "Invalid rollback"):
            self.validate()
        self.marker.unlink()
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            self.validate()

    def test_symlinked_slot(self):
        self.slot.rename(self.save / "real")
        self.slot.symlink_to(self.save / "real")
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            self.validate()

    def test_unsafe_record(self):
        self.marker.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            self.validate()
        self.marker.unlink()
        self.marker.symlink_to(self.old)
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            self.validate()

    def test_status_link(self):
        flag = self.save / "status"
        flag.unlink()
        flag.symlink_to(self.dest)
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            self.validate()

    def test_unknown_record(self):
        restore.record(self.marker.with_name("foreign"), "absent")
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            self.validate()

    def test_integrity_helper(self):
        # Substitute the fixture owner only. Exercise the actual isolated hashing code.
        check = integrity.ROOT_CHECK.replace("s.st_uid or s.st_gid", "s.st_uid != os.getuid()")
        signature = integrity.inventory(self.slot)
        def matches():
            return subprocess.run([sys.executable, "-I", "-S", "-c", check,
                                   self.slot, signature], capture_output=True).returncode == 0
        self.assertTrue(matches())
        self.old.write_text("tampered")
        self.assertFalse(matches())
        self.old.unlink()
        self.old.symlink_to("elsewhere")
        self.assertFalse(matches())

    def test_root_receipt(self):
        code = journal.SLOT_CHECK.replace("[*reversed(slot.parents), slot]", "[slot]")
        code = code.replace("s.st_uid or", "s.st_uid != os.getuid() or")
        def receipt(value):
            return subprocess.run([sys.executable, "-I", "-S", "-c", code, self.slot,
                                   "2", value], capture_output=True).returncode
        (self.slot / "receipt").write_text("existing")
        self.assertEqual(receipt("existing"), 0)
        self.assertNotEqual(receipt("absent"), 0)

    def test_hardlink_rejected(self):
        os.link(self.old, self.slot / "other")
        with self.assertRaisesRegex(ValueError, "hardlink"):
            integrity.inventory(self.slot)

    def test_nested_lock_and_concurrent_refusal(self):
        script = Path("lock.sh").read_text().replace("/run/lock/nitro-gruvbox", str(self.home / "lock"))
        (self.home / "lock.sh").write_text(script)
        subprocess.run(["bash", "-ec", """source ./lock.sh
bash -ec 'source ./lock.sh'
if bash -ec 'source ./lock.sh' 8<&- 9<&-; then exit 2; fi
"""], cwd=self.home, check=True, capture_output=True)

    def test_ambiguous_session(self):
        with patch("desktop.output", side_effect=["1", "User=1000\nClass=user\nType=unspecified"]):
            with self.assertRaisesRegex(ValueError, "Cannot rule out"):
                desktop.sessions(True)

    def test_coreutils_required(self):
        with patch("desktop.output", return_value="old version"), patch("desktop.shutil.which", return_value=True):
            with self.assertRaisesRegex(ValueError, "--no-copy"):
                desktop.capabilities()


class Release(unittest.TestCase):
    def test_provenance_tracks_all_checksums(self):
        import json
        groups = json.loads(Path("docs/assets.json").read_text())["assets"]
        expected = review.manifest(Path("snapshot/SHA256SUMS").read_text())
        seen = set()
        for group in groups.values():
            for path, sha in group["files"].items():
                self.assertEqual(sha, expected[path])
                seen.add(path)
        self.assertEqual(seen, review.REQUIRED)

    def test_font_selection(self):
        self.assertEqual(len(review.FONT_FILES), 48)
        for family in ("JetBrainsMonoNLNerdFontMono", "JetBrainsMonoNLNerdFont",
                       "JetBrainsMonoNerdFontMono"):
            self.assertIn(family + "-Regular.ttf", review.FONT_FILES)

    def test_greeter_rejects_duplicates_and_unapproved_paths(self):
        approved = b"background=" + review.GREETER_PATH.encode()
        review.check_greeter(approved)
        for bad in (b"background=/tmp/login.png", approved + b".bak",
                    approved + b"\nbackground = /tmp/login.png"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                review.check_greeter(bad)

    def test_release_wallpapers(self):
        self.assertEqual(review.IMAGES, ("mountain.png",))
        self.assertIn(review.LOGIN_SOURCE, review.REQUIRED)
        self.assertEqual(restore.SYSTEM[review.GREETER_PATH.lstrip("/")], review.LOGIN_SOURCE)
        self.assertIn(review.LOGIN_SOURCE, ("home/Pictures/mountain.png", review.LOGIN_IMAGE))
        self.assertEqual({x for x in review.REQUIRED if x.endswith((".png", ".jpg"))},
                         {"home/Pictures/mountain.png", review.LOGIN_SOURCE})

    def test_wallpaper_journal_compatibility(self):
        with tempfile.TemporaryDirectory() as tmp:
            save = Path(tmp)
            def paths():
                return {key for _, _, _, key in restore.targets(save, True)}
            first = paths()
            flag = save / "layout"
            flag.write_text("2")
            flag.chmod(0o600)
            second = paths()
            self.assertEqual(len(first - second), 12)
            self.assertEqual(len(second), 33)
            flag.write_text("3")
            current = paths()
            self.assertEqual(second - current, {
                "user/Pictures/city_sunset.png", "user/Pictures/brown_city_planet_w.jpg",
                "user/Pictures/gruvbox_image40.png", "system/usr/share/backgrounds/macOS-Mojave-Dark.jpg"})
            self.assertEqual(current - second, {"system" + review.GREETER_PATH})
            self.assertIn("user/Pictures/mountain.png", current)
            flag.write_text("4")
            with self.assertRaisesRegex(ValueError, "Unrecognized"):
                paths()
