import os
from uuid import uuid4

import wx
from core.models.document import Document
from core.config.settings import Settings
from core.session.cache import Cache
from gui.widgets.editor import BasicEditor, SyntaxEditor


class DocumentPanel(wx.Panel):
    def __init__(self, parent, doc=None):
        super().__init__(parent)
        self._doc = doc or Document()
        self._editor = None
        self._settings = Settings.get_instance()
        self._last_mod_time = 0
        self._draft_key = None
        self._create_editor()
        self._layout()

    def _create_editor(self):
        editor_type = self._doc.editor_type or self._settings.get("general", "default_editor", "basic")
        if editor_type == "syntax":
            self._editor = SyntaxEditor(self, self._doc)
        else:
            self._editor = BasicEditor(self, self._doc)

    def _layout(self):
        sizer = wx.BoxSizer(wx.VERTICAL)
        if self._editor:
            ctrl = self._editor.get_control()
            sizer.Add(ctrl, 1, wx.EXPAND)
        self.SetSizer(sizer)

    def check_external_changes(self):
        if not self._settings.get("file", "detect_external_changes", True):
            return
        path = self._doc.file_path
        if not path:
            return
        if not os.path.exists(path):
            if self._last_mod_time == 0:
                return
            self._last_mod_time = 0
            dlg = wx.MessageDialog(self,
                _("'{name}' appears to have been deleted or moved from disk. "
                  "Your content is still open here; saving will recreate the file at its original location.").format(name=self._doc.display_name),
                _("File Deleted"), wx.OK | wx.ICON_WARNING)
            dlg.ShowModal()
            dlg.Destroy()
            if self._editor:
                self._editor.set_modified(True)
            return
        try:
            mtime = os.path.getmtime(path)
        except OSError:
            return
        if self._last_mod_time == 0:
            self._last_mod_time = mtime
            return
        if mtime > self._last_mod_time:
            self._last_mod_time = mtime
            dlg = wx.MessageDialog(self,
                _("File '{name}' has been modified externally. Reload?").format(name=self._doc.display_name),
                _("File Changed"), wx.YES_NO | wx.ICON_QUESTION)
            if dlg.ShowModal() == wx.ID_YES:
                self.load_file(path, self._doc.encoding)
            dlg.Destroy()

    def get_editor(self):
        return self._editor

    def get_document(self):
        return self._doc

    def set_document(self, doc):
        self._doc = doc
        if self._editor:
            self._editor.set_document(doc)

    def load_file(self, file_path, encoding=None):
        from core.util.functions import read_file_with_encoding, detect_encoding
        
        if not os.path.exists(file_path):
            return

        size = os.path.getsize(file_path)
        threshold = self._settings.get("file", "lazy_load_threshold", 10 * 1024 * 1024)
        
        if size > threshold:
            dlg = wx.MessageDialog(self,
                _("File is very large ({size:.1f} MB). Opening may be slow.").format(size=size / 1024 / 1024),
                _("Large File"), wx.OK | wx.ICON_WARNING)
            dlg.ShowModal()
            dlg.Destroy()
        
        if encoding is None and self._settings.get("file", "detect_encoding", True):
            encoding = detect_encoding(file_path)
        elif encoding is None:
            encoding = self._settings.get("file", "default_encoding", "utf-8")
        
        content = read_file_with_encoding(file_path, encoding)
        self._doc.file_path = file_path
        self._doc.encoding = encoding
        self._doc.is_new = False
        self._doc.modified = False
        self._last_mod_time = os.path.getmtime(file_path)
        
        if self._editor:
            self._editor.set_text(content)
            self._editor.set_modified(False)
            if hasattr(self._editor, 'set_file'):
                self._editor.set_file(file_path)

    def save_file(self, file_path=None, encoding=None):
        from core.util.functions import write_file_atomic, create_backup
        if file_path is None:
            file_path = self._doc.file_path
        if not file_path:
            return False
        if encoding is None:
            encoding = self._doc.encoding or "utf-8"
        if self._settings.get("file", "backup_enabled", True) and os.path.exists(file_path):
            create_backup(file_path, self._settings.get("file", "backup_directory", ""))
        content = self._editor.get_text() if self._editor else ""
        write_file_atomic(file_path, content, encoding)
        if self._draft_key != file_path:
            Cache.get_instance().discard_snapshot(file_path)
        self.discard_draft()
        self._doc.file_path = file_path
        self._doc.encoding = encoding
        self._doc.modified = False
        self._doc.is_new = False
        if os.path.exists(file_path):
            self._last_mod_time = os.path.getmtime(file_path)
        if self._editor:
            self._editor.set_modified(False)
        return True

    def restore_draft(self, draft_key, content):
        self._draft_key = draft_key
        self._editor.set_text(content)
        self._editor.set_modified(True)

    def snapshot_draft(self):
        if not self._draft_key:
            self._draft_key = self._doc.file_path or f"untitled_{uuid4().hex}"
        Cache.get_instance().save_snapshot(self._draft_key, self.get_text())

    def discard_draft(self):
        if self._draft_key and Cache.get_instance().discard_snapshot(self._draft_key):
            self._draft_key = None

    def is_modified(self):
        return self._editor.is_modified() if self._editor else False

    def get_text(self):
        return self._editor.get_text() if self._editor else ""

    def set_text(self, text):
        if self._editor:
            self._editor.set_text(text)

    def apply_settings(self):
        if self._editor:
            self._editor.apply_settings()
