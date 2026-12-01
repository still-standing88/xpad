import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import core.util.i18n
from core.session.cache import Cache
from core.session.recovery import Recovery
from gui.dialogs.recovery_dialog import RecoveryDialog


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        patcher = patch("core.session.cache.get_user_data_dir", return_value=Path(directory.name))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.cache = Cache()
        patcher = patch.object(Cache, "get_instance", return_value=self.cache)
        patcher.start()
        self.addCleanup(patcher.stop)

    def keys_at_startup(self):
        return {entry["doc_path"] for entry in Recovery().get_recoverable_docs()}

    def review(self, checked, **action):
        recovery = Recovery()
        state = SimpleNamespace(_recovery=recovery, _docs=recovery.get_recoverable_docs(),
                                restored=[], _show_drafts=Mock(), EndModal=Mock())
        state._list = SimpleNamespace(IsChecked=lambda index: state._docs[index]["doc_path"] in checked)
        RecoveryDialog._resolve(state, **action)
        return state

    def test_restore_selected_discards_unchecked_on_next_startup(self):
        self.cache.save_snapshot("restore.txt", "restore this")
        self.cache.save_snapshot("skip.txt", "discard this")
        result = self.review({"restore.txt"}, restore_selected=True)
        self.assertEqual(result.restored, [("restore.txt", "restore this")])
        self.assertEqual(self.keys_at_startup(), {"restore.txt"})
        self.cache.save_snapshot("skip.txt", "a different draft")
        self.assertIn("skip.txt", self.keys_at_startup())

    def test_discard_selected_leaves_other_drafts_for_this_review(self):
        self.cache.save_snapshot("one.txt", "one")
        self.cache.save_snapshot("two.txt", "two")
        result = self.review({"one.txt"})
        self.assertEqual([doc["doc_path"] for doc in result._docs], ["two.txt"])
        result.EndModal.assert_not_called()
        self.assertEqual(self.keys_at_startup(), {"two.txt"})
        self.review(set(), discard_all=True)
        self.assertEqual(self.keys_at_startup(), set())
