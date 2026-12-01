import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import wx

import core.util.i18n
from core.config.key_config import KeyConfig
from core.text_tools import count_words, transform_lines
from core.util.functions import write_json
from gui.shell.shortcuts import captured_shortcut, parse_shortcut


class TextToolsTests(unittest.TestCase):
    def test_word_boundaries(self):
        examples = {
            "": 0,
            "... !!! 🐈": 0,
            "It's a well-known test, 1,000.5 and x_y.": 8,
            "It’s cafe\u0301 au lait — السَّلَامُ عليكم.": 6,
            "１２.４,3 Декабрь": 2,
            "a...b a--b a’ b": 6,
        }
        for text, expected in examples.items():
            with self.subTest(text=text):
                self.assertEqual(count_words(text), expected)

    def test_transforms_preserve_line_endings_and_final_newline(self):
        self.assertEqual(transform_lines("banana\r\nApple\rberry\n", "sort_lines"),
                         "Apple\r\nbanana\rberry\n")
        self.assertEqual(transform_lines("A\r\nB\r\nA\r\n", "remove_duplicate_lines"),
                         "A\r\nB\r\n")
        self.assertEqual(transform_lines(" a \t\r\n b\t", "trim_trailing_whitespace"), " a\r\n b")
        self.assertEqual(transform_lines("", "remove_duplicate_lines"), "")


class ShortcutTests(unittest.TestCase):
    def test_capture_and_manual_entry_match(self):
        event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        event.SetKeyCode(ord("+"))
        event.SetControlDown(True)
        event.SetShiftDown(True)
        self.assertEqual(captured_shortcut(event), parse_shortcut("Control++"))
        self.assertEqual(str(captured_shortcut(event)), "Ctrl+Shift+=")

    def test_invalid_input(self):
        for text in ("Ctrl+A+B", "Ctrl+Ctrl+K", "Any+K", "K", "Ctrl+F25"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_shortcut(text)
        if wx.Platform == "__WXMSW__":
            with self.assertRaises(ValueError):
                parse_shortcut("Alt+Tab")

    def test_legacy_overrides_and_disabled_bindings_survive_reload(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_json(root / "key_config.json", {"file": {"new": "F9", "save": ""}, "edit": None})
            with patch("core.config.key_config.get_user_data_dir", return_value=root):
                config = KeyConfig()
                self.assertEqual(config.get("file", "new"), "F9")
                self.assertEqual(config.get("file", "save"), "")
                self.assertEqual(config.get("edit", "copy"), "Ctrl+C")
                draft = config.get_all()
                draft["_disabled"].append("file.new")
                config.commit(draft)
                reloaded = KeyConfig()
                self.assertEqual(reloaded.get("file", "new"), "")
                self.assertEqual(reloaded.get_all()["file"]["new"], "F9")
