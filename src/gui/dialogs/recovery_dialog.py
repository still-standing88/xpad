from datetime import datetime
from pathlib import Path

import wx


class RecoveryDialog(wx.Dialog):
    def __init__(self, parent, recovery, docs):
        super().__init__(parent, title=_("Recover Unsaved Changes"), size=(580, 350),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self._recovery = recovery
        self._docs = docs
        self.restored = []
        self._create_ui()

    def _create_ui(self):
        sizer = wx.BoxSizer(wx.VERTICAL)
        label = wx.StaticText(self, label=_("Choose which drafts to restore. Unchecked drafts will be discarded."))
        label.Wrap(self.FromDIP(530))
        sizer.Add(label, 0, wx.EXPAND | wx.ALL, 10)

        self._list = wx.CheckListBox(self)
        self._list.SetName(_("Recoverable documents"))
        self._show_drafts([True] * len(self._docs))
        sizer.Add(self._list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)

        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        restore_btn = wx.Button(self, label=_("Restore Selected"))
        discard_btn = wx.Button(self, label=_("Discard Selected"))
        skip_btn = wx.Button(self, label=_("Skip Recovery"))
        btn_sizer.Add(restore_btn, 0, wx.RIGHT, 5)
        btn_sizer.Add(discard_btn, 0, wx.RIGHT, 5)
        btn_sizer.Add(skip_btn)
        sizer.Add(btn_sizer, 0, wx.ALL | wx.ALIGN_RIGHT, 10)

        self.Bind(wx.EVT_BUTTON, self._on_restore, restore_btn)
        self.Bind(wx.EVT_BUTTON, self._on_discard, discard_btn)
        self.Bind(wx.EVT_BUTTON, self._on_skip, skip_btn)
        self.SetSizer(sizer)

    def _show_drafts(self, checks):
        names = []
        for doc in self._docs:
            path = doc["doc_path"]
            untitled = not path or (path.startswith("untitled_") and Path(path).name == path)
            name = _("Untitled") if untitled else path
            date = datetime.fromtimestamp(doc["timestamp"]).strftime("%Y-%m-%d %H:%M:%S")
            names.append(f"{name} ({date})")
        self._list.Set(names)
        for index, checked in enumerate(checks):
            self._list.Check(index, checked)

    def _resolve(self, restore_selected=False, discard_all=False):
        pending = []
        checks = []
        failed = False
        for index, doc in enumerate(self._docs):
            checked = self._list.IsChecked(index)
            path = doc["doc_path"]
            try:
                if restore_selected and checked:
                    content = self._recovery.recover(path)
                    if content is not None:
                        self.restored.append((path, content))
                    continue
                if restore_selected or discard_all or checked:
                    if self._recovery.discard(path):
                        continue
                    failed = True
            except OSError:
                failed = True
            pending.append(doc)
            checks.append(checked)

        self._docs = pending
        if not pending:
            self.EndModal(wx.ID_OK)
            return
        self._show_drafts(checks)
        if failed:
            wx.MessageBox(_("Some drafts could not be processed. They are still listed."),
                          _("Recover Unsaved Changes"), wx.OK | wx.ICON_WARNING, self)

    def _on_restore(self, event):
        self._resolve(restore_selected=True)

    def _on_discard(self, event):
        self._resolve()

    def _on_skip(self, event):
        self._resolve(discard_all=True)
