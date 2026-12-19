import os
import plistlib
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from ink2md.cli import main
from ink2md.service import LABEL, agent


def result(code=0, output=""):
    return subprocess.CompletedProcess([], code, output, "")


class ServiceTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path = self.root / "Library" / "LaunchAgents" / f"{LABEL}.plist"
        for mock in (
            patch("ink2md.service.sys.platform", "darwin"),
            patch("ink2md.service.Path.home", return_value=self.root),
            patch(
                "ink2md.service.load_settings",
                return_value=(self.root, self.root, True, None, None),
            ),
        ):
            mock.start()
            self.addCleanup(mock.stop)

    @patch("ink2md.service.launchctl")
    def test_start_status_and_stop(self, ctl):
        ctl.side_effect = [
            result(113),
            result(),
            result(),
            result(0, "state = waiting\nlast exit code = 0"),
            result(),
            result(),
            result(113),
        ]
        self.assertEqual(main(["service", "start", "--interval", "60"]), 0)
        data = plistlib.loads(self.path.read_bytes())
        self.assertEqual(
            data["ProgramArguments"],
            [sys.executable, "-I", "-m", "ink2md.cli", "scan", "--scheduled"],
        )
        self.assertTrue(data["RunAtLoad"])
        self.assertEqual(data["StartInterval"], 60)
        self.assertEqual(self.path.stat().st_mode & 0o077, 0)
        self.assertEqual(main(["service", "start"]), 0)
        self.assertEqual(ctl.call_count, 3)
        self.assertEqual(main(["service", "status"]), 0)
        self.assertEqual(main(["service", "stop"]), 0)
        self.assertFalse(self.path.exists())
        self.assertEqual(main(["service", "stop"]), 0)

    @patch("ink2md.service.launchctl", side_effect=[result(113), result(5)])
    def test_failed_install_keeps_login_clean(self, ctl):
        self.assertEqual(main(["service", "start"]), 1)
        self.assertFalse(self.path.exists())

    @patch("ink2md.service.launchctl", side_effect=[result(), result(5)])
    def test_failed_unload_keeps_plist(self, ctl):
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(plistlib.dumps(agent(300)))
        self.assertEqual(main(["service", "stop"]), 1)
        self.assertTrue(self.path.exists())

    @patch("ink2md.service.launchctl")
    def test_invalid_interval(self, ctl):
        with self.assertRaises(SystemExit):
            main(["service", "start", "--interval", "0"])
        ctl.assert_not_called()

    @patch("ink2md.cli.load_settings")
    def test_no_fallback_to_default_folders(self, settings):
        settings.return_value = (self.root, self.root, False, None, None)
        self.assertEqual(main(["scan", "--scheduled"]), 1)

    @patch("ink2md.cli.load_settings")
    @patch("ink2md.cli.convert_update")
    def test_scheduled_scan_defers_sync_and_reloads_settings(self, convert, settings):
        pdf = self.root / "Example.pdf"
        pdf.touch()
        settings.return_value = (self.root, self.root, True, None, None)
        self.assertEqual(main(["scan", "--scheduled"]), 0)
        convert.assert_not_called()
        os.utime(pdf, (1, 1))
        self.assertEqual(main(["scan", "--scheduled"]), 0)
        self.assertEqual(convert.call_args.args[0], pdf)
        self.assertEqual(convert.call_args.kwargs["notes_dir"], self.root.resolve())
        self.assertEqual(settings.call_count, 2)
