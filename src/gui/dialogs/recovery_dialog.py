import wx
from datetime import datetime
from core.session.recovery import Recovery
from core.session.cache import Cache


class RecoveryDialog(wx.Dialog):
    def __init__(self, parent):
        super().__init__(parent, title=_("Recover Unsaved Changes"), size=(500, 350))
        self._recovery = Recovery.get_instance()
        self._cache = Cache.get_instance()
        self._docs = self._recovery.get_recoverable_docs()
        self.restored = []
        self._create_ui()

    def _create_ui(self):
        sizer = wx.BoxSizer(wx.VERTICAL)
        label = wx.StaticText(self, label=_("The following unsaved documents can be recovered:"))
        sizer.Add(label, 0, wx.ALL, 10)

        self._list = wx.CheckListBox(self, choices=[
            f"{d['doc_path'] or _('Untitled')} ({datetime.fromtimestamp(d['timestamp']).strftime('%Y-%m-%d %H:%M:%S')})"
            for d in self._docs
        ])
        self._list.SetName(_("Recoverable documents"))
        for i in range(self._list.GetCount()):
            self._list.Check(i, True)
        sizer.Add(self._list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)

        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        restore_btn = wx.Button(self, label=_("Restore Selected"))
        discard_btn = wx.Button(self, label=_("Discard Selected"))
        discard_all_btn = wx.Button(self, label=_("Discard All"))
        close_btn = wx.Button(self, wx.ID_CLOSE, _("Close"))
        btn_sizer.Add(restore_btn, 0, wx.RIGHT, 5)
        btn_sizer.Add(discard_btn, 0, wx.RIGHT, 5)
        btn_sizer.Add(discard_all_btn, 0, wx.RIGHT, 5)
        btn_sizer.Add(close_btn)
        sizer.Add(btn_sizer, 0, wx.ALL | wx.ALIGN_RIGHT, 10)

        self.Bind(wx.EVT_BUTTON, self._on_restore, restore_btn)
        self.Bind(wx.EVT_BUTTON, self._on_discard, discard_btn)
        self.Bind(wx.EVT_BUTTON, self._on_discard_all, discard_all_btn)
        self.Bind(wx.EVT_BUTTON, lambda e: self.EndModal(wx.ID_CLOSE), close_btn)

        self.SetSizer(sizer)

    def _checked_docs(self):
        return [self._docs[i] for i in range(self._list.GetCount()) if self._list.IsChecked(i)]

    def _on_restore(self, event):
        for d in self._checked_docs():
            content = self._recovery.recover(d["doc_path"])
            if content is not None:
                self.restored.append((d["doc_path"], content))
        self.EndModal(wx.ID_OK)

    def _on_discard(self, event):
        for d in self._checked_docs():
            self._recovery.mark_recovered(d["doc_path"])
            self._cache.discard_snapshot(d["doc_path"])
        self.EndModal(wx.ID_OK)

    def _on_discard_all(self, event):
        for d in self._docs:
            self._recovery.mark_recovered(d["doc_path"])
            self._cache.discard_snapshot(d["doc_path"])
        self.EndModal(wx.ID_OK)
