import io
import unittest
from unittest.mock import patch

from climash import engine, main
from climash.themes import THEMES


class TerminalTests(unittest.TestCase):
    def setUp(self):
        self.output = io.StringIO()
        self.output.isatty = lambda: True
        stdout = patch("sys.stdout", self.output)
        stdout.start()
        self.addCleanup(stdout.stop)
        self.player = engine.AnimationEngine(THEMES["snow"])

    def test_foreground_failure_never_hides_the_cursor(self):
        with (
            patch.object(self.player, "_get_terminal_size", return_value=(40, 4)),
            patch.object(engine, "render_frame", side_effect=RuntimeError),
            self.assertRaises(RuntimeError),
        ):
            self.player._run()
        self.player.stop()
        output = self.output.getvalue()
        self.assertNotIn("\033[?25l", output)
        self.assertNotIn(engine.SHOW_CURSOR, output)
        self.assertNotIn("\033[3;1H", output)
        self.assertTrue(output.endswith(engine.RESTORE_CURSOR))

    def test_shrink_before_daemon_cleanup_preserves_prompt_rows(self):
        self.player.daemon = True

        def resize(*args):
            self.player._get_terminal_size.return_value = (40, 2)
            self.player._stop_event.set()

        with patch.object(self.player, "_get_terminal_size", return_value=(40, 3)), \
                patch.object(engine, "render_frame", return_value=["test"]), \
                patch("time.sleep", side_effect=resize):
            self.player._run()
        self.assertEqual(self.output.getvalue(),
                         engine.SAVE_CURSOR + "\033[1;1H\033[2Ktest" + engine.RESTORE_CURSOR)

    def test_reset_only_writes_to_a_terminal(self):
        with patch("sys.argv", ["climash", "reset"]):
            self.output.isatty = lambda: False
            main.main()
            self.assertEqual(self.output.getvalue(), "")
            self.output.isatty = lambda: True
            main.main()
            self.assertEqual(self.output.getvalue(), "\033[0m" + engine.SHOW_CURSOR)

    def test_tiny_terminal_waits_instead_of_drawing(self):
        with (
            patch.object(self.player, "_get_terminal_size", return_value=(40, 2)),
            patch.object(self.player._stop_event, "is_set", side_effect=[False, True]),
            patch.object(self.player._stop_event, "wait") as wait,
        ):
            self.player._run()
        wait.assert_called_once_with(engine.FRAME_SLEEP)
        self.assertEqual(self.output.getvalue(), "")

    def test_redirected_output_and_closed_terminal(self):
        self.output.isatty = lambda: False
        with self.assertRaisesRegex(SystemExit, "requires a terminal"):
            main.cmd_start(None)
        self.player._stop_event.set()
        self.player._run()
        self.assertEqual(self.output.getvalue(), "")
        self.output.close()
        self.player.stop()
