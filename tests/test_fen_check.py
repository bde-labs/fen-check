import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest import mock

from fen_check import judge
from fen_check import cli

ROOT = Path(__file__).resolve().parent.parent
START = b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
RECORDS = [START, b"rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1", b"rnbqkbnr/pp1ppppp/8/2p5/4P3/8/PPPP1PPP/RNBQKBNR w KQkq c6 0 2", b"rnbqkbnr/pp1ppppp/8/2p5/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq - 1 2", b"4k3/8/8/8/8/8/4P3/4K3 w - - 5 39"]
EMPTY = b"8/8/8/8/8/8/8/8 w - - 0 1"


class Tests(unittest.TestCase):
    def run_cli(self, args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(args)
        return code, out.getvalue(), err.getvalue()

    def usage(self, args):
        self.assertEqual(self.run_cli(args), (2, "", "usage: fen-check <file>\n"))

    def verdict(self, data, result):
        self.assertEqual(judge(data), (0 if result == "fen ok" else 1, result + "\n"))

    def test_no_args_usage(self): self.usage([])
    def test_two_paths_usage(self):
        with mock.patch.object(cli.os, "lstat") as lstat:
            self.usage(["a", "b"])
            lstat.assert_not_called()
    def test_unknown_flag_usage(self): self.usage(["--unknown"])
    def test_double_dash_usage(self): self.usage(["--"])
    def test_short_unknown_usage(self): self.usage(["-z"])
    def test_newline_in_flag_usage(self): self.usage(["--bad\nflag"])
    def test_help_short(self): self.assertEqual(self.run_cli(["-h"]), (0, "fen-check <file>\nCheck one saved Forsyth-Edwards Notation record.\n", ""))
    def test_help_long(self): self.assertEqual(self.run_cli(["--help"]), (0, "fen-check <file>\nCheck one saved Forsyth-Edwards Notation record.\n", ""))
    def test_help_with_path_is_usage(self): self.usage(["--help", "file"])
    def test_dash_is_missing_file(self):
        with mock.patch.object(cli.os, "lstat", side_effect=FileNotFoundError), mock.patch.object(sys, "stdin") as stdin:
            self.assertEqual(self.run_cli(["-"]), (1, "error unreadable\n", ""))
            stdin.read.assert_not_called()
    def module_usage(self, module):
        result = subprocess.run([sys.executable, "-B", "-m", module], cwd=ROOT, capture_output=True)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b"", cli.USAGE.encode()))
    def test_module_main_usage(self): self.module_usage("fen_check")
    def test_module_cli_usage(self): self.module_usage("fen_check.cli")
    def test_missing_path_unreadable(self): self.assertEqual(self.run_cli([str(ROOT / "missing")]), (1, "error unreadable\n", ""))
    def test_directory_unreadable(self):
        with mock.patch("builtins.open") as opened:
            self.assertEqual(self.run_cli([str(ROOT / "samples")]), (1, "error unreadable\n", ""))
            opened.assert_not_called()
    def test_symlink_does_not_open(self):
        with mock.patch.object(cli.os, "lstat", return_value=mock.Mock(st_mode=0o120777)), mock.patch("builtins.open") as opened:
            self.assertEqual(self.run_cli(["link"]), (1, "error symlink\n", ""))
            opened.assert_not_called()
    def test_open_oserror_unreadable(self):
        with mock.patch("builtins.open", side_effect=OSError):
            self.assertEqual(self.run_cli([str(ROOT / "samples/clean.txt")]), (1, "error unreadable\n", ""))
    def test_read_oserror_unreadable(self):
        source = mock.MagicMock()
        source.__enter__.return_value = source
        source.read.side_effect = IsADirectoryError()
        with mock.patch("builtins.open", return_value=source):
            self.assertEqual(self.run_cli([str(ROOT / "samples/clean.txt")]), (1, "error unreadable\n", ""))
        source.read.assert_called_once_with(105)
        source.__exit__.assert_called_once()
    def test_too_large(self): self.verdict(b"A" * 105, "error too-large")
    def test_104_bytes_bad_char(self): self.verdict(b"A" * 104, "error bad-char")
    def test_five_printed_records(self):
        for record in RECORDS:
            with self.subTest(record=record): self.verdict(record, "fen ok")
    def test_page_indent_bad_line(self): self.verdict(b"  " + START, "error bad-line")
    def test_bare_line_matches_one_lf(self): self.assertEqual(judge(START), judge(START + b"\n"))
    def test_second_lf_and_cr_and_crlf_are_bad_char(self):
        for suffix in (b"\n\n", b"\r", b"\r\n"):
            self.verdict(START + suffix, "error bad-char")
    def test_tab_vt_nbsp_nul_number_sign_uppercase_w_and_unicode_digit_are_bad_char(self):
        for char in (b"\t", b"\v", b"\f", b"\xc2\xa0", b"\x00", chr(35).encode(), b"W", "١".encode(), b"+", b"x"):
            self.verdict(START + char, "error bad-char")
    def test_empty_lone_lf_missing_field_double_space_lead_and_trail_are_bad_line(self):
        for data in (b"", b"\n", b"8/8/8/8/8/8/8/8 w - - 0", EMPTY.replace(b" w ", b"  w "), b" " + EMPTY, EMPTY + b" "):
            self.verdict(data, "error bad-line")
    def test_qkkq_bad_castling(self): self.verdict(START.replace(b"KQkq", b"QKkq"), "error bad-castling")
    def test_fifteen_castling_subsequences(self):
        for value in (b"K", b"Q", b"k", b"q", b"KQ", b"Kk", b"Kq", b"Qk", b"Qq", b"kq", b"KQk", b"KQq", b"Kkq", b"Qkq", b"KQkq"):
            self.verdict(EMPTY.replace(b" w - ", b" w " + value + b" "), "fen ok")
    def test_kk_and_qk_bad_castling(self):
        for value in (b"KK", b"QK"):
            self.verdict(EMPTY.replace(b" w - ", b" w " + value + b" "), "error bad-castling")
    def test_printed_e3_passes_and_white_e3_fails(self):
        self.verdict(RECORDS[1], "fen ok")
        self.verdict(RECORDS[1].replace(b" b ", b" w "), "error bad-en-passant")
    def test_printed_c6_passes_and_black_c6_fails(self):
        self.verdict(RECORDS[2], "fen ok")
        self.verdict(RECORDS[2].replace(b" w ", b" b "), "error bad-en-passant")
    def test_e4_for_black_and_e5_for_white_fail(self):
        for color, square in ((b"b", b"e4"), (b"w", b"e5")):
            self.verdict(b"8/8/8/8/8/8/8/8 " + color + b" - " + square + b" 0 1", "error bad-en-passant")
    def test_seven_ranks(self): self.verdict(EMPTY.replace(b"8/8/8/8/8/8/8/8", b"8/8/8/8/8/8/8"), "error bad-placement")
    def test_adjacent_digits_71(self): self.verdict(EMPTY.replace(b"8/", b"71/", 1), "error bad-placement")
    def test_digit_0_and_digit_9_in_a_rank(self):
        for value in (b"0", b"9"): self.verdict(EMPTY.replace(b"8/", value + b"/", 1), "error bad-placement")
    def test_rank_sum_7_and_rank_sum_9(self):
        for value in (b"7", b"8P"): self.verdict(EMPTY.replace(b"8/", value + b"/", 1), "error bad-placement")
    def test_empty_rank_and_nine_ranks(self):
        for value in (b"", b"8/8"): self.verdict(EMPTY.replace(b"8/", value + b"/", 1), "error bad-placement")
    def test_color_p_is_bad_color_and_uppercase_w_is_bad_char(self):
        self.verdict(EMPTY.replace(b" w ", b" p "), "error bad-color")
        self.verdict(EMPTY.replace(b" w ", b" W "), "error bad-char")
    def test_halfmove_0_100_and_ten_digits_pass_and_01_and_eleven_digits_fail(self):
        for value in (b"0", b"100", b"9999999999", b"01", b"99999999999"):
            self.verdict(EMPTY.replace(b" 0 1", b" " + value + b" 1"), "error bad-halfmove" if value in (b"01", b"99999999999") else "fen ok")
    def test_fullmove_0_and_00_fail_and_1_39_and_ten_digits_pass(self):
        for value in (b"0", b"00", b"1", b"39", b"9999999999", b"99999999999"):
            self.verdict(EMPTY[:-1] + value, "error bad-fullmove" if value in (b"0", b"00", b"99999999999") else "fen ok")
    def test_empty_board_and_castling_without_a_king_pass(self):
        self.verdict(EMPTY, "fen ok")
        self.verdict(EMPTY.replace(b" w - ", b" w K "), "fen ok")
    def test_bad_rank_wins_over_bad_color(self): self.verdict(b"7/8/8/8/8/8/8/8 p KQkq - 0 1", "error bad-placement")
    def test_bad_char_wins_over_bad_line(self): self.verdict(b"W", "error bad-char")
    def test_stdout_does_not_contain_input_marker(self):
        code, out, err = self.run_cli([str(ROOT / "samples/failing.txt")])
        self.assertEqual((code, out, err), (1, "error bad-castling\n", ""))
        self.assertNotIn("QKkq", out)
    def test_clean_sample(self):
        self.assertEqual((ROOT / "samples/clean.txt").read_bytes(), START + b"\n")
        self.assertEqual(self.run_cli([str(ROOT / "samples/clean.txt")]), (0, "fen ok\n", ""))
    def test_failing_sample(self):
        self.assertEqual((ROOT / "samples/failing.txt").read_bytes(), START.replace(b"KQkq", b"QKkq") + b"\n")
        self.assertEqual(self.run_cli([str(ROOT / "samples/failing.txt")]), (1, "error bad-castling\n", ""))
    def test_packaging_metadata(self):
        text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        for entry in ('requires = ["setuptools>=77"]', 'name = "fen-check"', 'version = "0.1.0"', 'license = "MIT"', 'fen-check = "fen_check.cli:main"', 'packages = ["fen_check"]'):
            self.assertIn(entry, text)
    def test_check_script_offline(self):
        text = (ROOT / "check").read_text(encoding="utf-8")
        self.assertIn("python3 -B -m unittest discover -s tests", text)
        self.assertTrue(os.access(ROOT / "check", os.X_OK))


if __name__ == "__main__":
    unittest.main()
