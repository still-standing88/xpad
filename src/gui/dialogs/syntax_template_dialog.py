import wx
from core.config.profile_store import ProfileStore
from core.models.syntax_template import SyntaxTemplate


class ProfileEditDialog(wx.Dialog):
    def __init__(self, parent, profile=None):
        super().__init__(parent, title=_("Profile"), size=(440, 420))
        self._profile = profile
        self._create_ui()

    def _create_ui(self):
        sizer = wx.BoxSizer(wx.VERTICAL)
        grid = wx.FlexGridSizer(2, 2, 8, 8)
        grid.AddGrowableCol(1, 1)

        grid.Add(wx.StaticText(self, label=_("Name:")), 0, wx.ALIGN_CENTER_VERTICAL)
        self._name = wx.TextCtrl(self, value=self._profile.name if self._profile else "")
        self._name.SetName(_("Profile name"))
        grid.Add(self._name, 1, wx.EXPAND)

        grid.Add(wx.StaticText(self, label=_("File extensions (comma-separated):")), 0, wx.ALIGN_CENTER_VERTICAL)
        self._ext = wx.TextCtrl(self, value=", ".join(self._profile.file_extensions) if self._profile else "")
        self._ext.SetName(_("File extensions, comma-separated"))
        grid.Add(self._ext, 1, wx.EXPAND)

        sizer.Add(grid, 0, wx.EXPAND | wx.ALL, 10)

        sizer.Add(wx.StaticText(self, label=_("Keywords (comma-separated):")), 0, wx.LEFT | wx.RIGHT, 10)
        self._kw = wx.TextCtrl(self, value=", ".join(self._profile.keywords) if self._profile else "", style=wx.TE_MULTILINE)
        self._kw.SetName(_("Keywords, comma-separated"))
        sizer.Add(self._kw, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 10)

        sizer.Add(wx.StaticText(self, label=_("Snippets, one per line as trigger=expansion:")), 0, wx.LEFT | wx.RIGHT | wx.TOP, 10)
        snippet_lines = "\n".join(f"{k}={v}" for k, v in (self._profile.snippets.items() if self._profile else []))
        self._snippets = wx.TextCtrl(self, value=snippet_lines, style=wx.TE_MULTILINE)
        self._snippets.SetName(_("Snippets, one per line as trigger equals expansion"))
        sizer.Add(self._snippets, 1, wx.EXPAND | wx.ALL, 10)

        btn_sizer = wx.StdDialogButtonSizer()
        ok_btn = wx.Button(self, wx.ID_OK)
        cancel_btn = wx.Button(self, wx.ID_CANCEL)
        btn_sizer.AddButton(ok_btn)
        btn_sizer.AddButton(cancel_btn)
        btn_sizer.Realize()
        sizer.Add(btn_sizer, 0, wx.ALL | wx.ALIGN_RIGHT, 10)
        self.SetSizer(sizer)

    def get_profile(self):
        exts = [e.strip() for e in self._ext.GetValue().split(",") if e.strip()]
        exts = [e if e.startswith(".") else "." + e for e in exts]
        kws = [k.strip() for k in self._kw.GetValue().split(",") if k.strip()]
        snippets = {}
        for line in self._snippets.GetValue().splitlines():
            if "=" not in line:
                continue
            trigger, expansion = line.split("=", 1)
            trigger = trigger.strip()
            if trigger:
                snippets[trigger] = expansion
        return SyntaxTemplate(name=self._name.GetValue().strip(), file_extensions=exts, keywords=kws, snippets=snippets)


class SyntaxTemplateDialog(wx.Dialog):
    def __init__(self, parent):
        super().__init__(parent, title=_("Autocomplete Profiles"), size=(550, 400))
        self._store = ProfileStore.get_instance()
        self._create_ui()
        self._refresh_list()

    def _create_ui(self):
        sizer = wx.BoxSizer(wx.VERTICAL)

        list_label = wx.StaticText(self, label=_("Profiles:"))
        sizer.Add(list_label, 0, wx.LEFT | wx.TOP, 10)

        self._list = wx.ListBox(self)
        self._list.SetName(_("Autocomplete profiles"))
        sizer.Add(self._list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)

        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        add_btn = wx.Button(self, label=_("Add"))
        edit_btn = wx.Button(self, label=_("Edit"))
        delete_btn = wx.Button(self, label=_("Delete"))
        btn_sizer.Add(add_btn)
        btn_sizer.Add(edit_btn, 0, wx.LEFT, 5)
        btn_sizer.Add(delete_btn, 0, wx.LEFT, 5)
        sizer.Add(btn_sizer, 0, wx.ALL | wx.ALIGN_RIGHT, 10)

        close_btn = wx.Button(self, wx.ID_CLOSE)
        sizer.Add(close_btn, 0, wx.ALL | wx.ALIGN_RIGHT, 5)

        self.Bind(wx.EVT_BUTTON, self._on_add, add_btn)
        self.Bind(wx.EVT_BUTTON, self._on_edit, edit_btn)
        self.Bind(wx.EVT_BUTTON, self._on_delete, delete_btn)
        self.Bind(wx.EVT_BUTTON, lambda e: self.EndModal(wx.ID_CLOSE), close_btn)

        self.SetSizer(sizer)

    def _refresh_list(self):
        self._list.Clear()
        for p in self._store.get_all():
            self._list.Append(p.name)

    def _on_add(self, event):
        dlg = ProfileEditDialog(self)
        if dlg.ShowModal() == wx.ID_OK:
            profile = dlg.get_profile()
            if profile.name:
                self._store.add(profile)
                self._refresh_list()
        dlg.Destroy()

    def _on_edit(self, event):
        sel = self._list.GetSelection()
        if sel == wx.NOT_FOUND:
            return
        name = self._list.GetString(sel)
        existing = self._store.get_by_name(name)
        dlg = ProfileEditDialog(self, profile=existing)
        if dlg.ShowModal() == wx.ID_OK:
            profile = dlg.get_profile()
            if profile.name:
                self._store.update(name, profile)
                self._refresh_list()
        dlg.Destroy()

    def _on_delete(self, event):
        sel = self._list.GetSelection()
        if sel == wx.NOT_FOUND:
            return
        name = self._list.GetString(sel)
        confirm = wx.MessageDialog(self, _("Delete profile '{name}'?").format(name=name), _("Confirm Delete"), wx.YES_NO | wx.ICON_QUESTION)
        if confirm.ShowModal() == wx.ID_YES:
            self._store.delete(name)
            self._refresh_list()
        confirm.Destroy()
