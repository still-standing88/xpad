import wx
from core.config.settings import Settings


class FindDialog(wx.Dialog):
    def __init__(self, parent, editor, replace_mode=False):
        title = _("Find and Replace") if replace_mode else _("Find")
        super().__init__(parent, title=title, size=(450, 280))
        self._editor = editor
        self._replace_mode = replace_mode
        self._settings = Settings.get_instance()
        self._create_ui()

    def _create_ui(self):
        sizer = wx.BoxSizer(wx.VERTICAL)

        find_sizer = wx.BoxSizer(wx.HORIZONTAL)
        find_sizer.Add(wx.StaticText(self, label=_("Find:")), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self._find_text = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER)
        self._find_text.SetName(_("Find"))
        find_sizer.Add(self._find_text, 1, wx.EXPAND)
        sizer.Add(find_sizer, 0, wx.EXPAND | wx.ALL, 10)

        if self._replace_mode:
            replace_sizer = wx.BoxSizer(wx.HORIZONTAL)
            replace_sizer.Add(wx.StaticText(self, label=_("Replace:")), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
            self._replace_text = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER)
            self._replace_text.SetName(_("Replace"))
            replace_sizer.Add(self._replace_text, 1, wx.EXPAND)
            sizer.Add(replace_sizer, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        options_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self._case_cb = wx.CheckBox(self, label=_("Case sensitive"))
        self._whole_cb = wx.CheckBox(self, label=_("Whole word"))
        self._regex_cb = wx.CheckBox(self, label=_("Regex"))
        self._wrap_cb = wx.CheckBox(self, label=_("Wrap around"))
        self._wrap_cb.SetValue(True)
        options_sizer.Add(self._case_cb)
        options_sizer.Add(self._whole_cb, 0, wx.LEFT, 10)
        options_sizer.Add(self._regex_cb, 0, wx.LEFT, 10)
        options_sizer.Add(self._wrap_cb, 0, wx.LEFT, 10)
        sizer.Add(options_sizer, 0, wx.LEFT | wx.BOTTOM, 10)

        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        find_next_btn = wx.Button(self, label=_("Find Next"))
        find_prev_btn = wx.Button(self, label=_("Find Previous"))
        btn_sizer.Add(find_next_btn)
        btn_sizer.Add(find_prev_btn, 0, wx.LEFT, 5)

        if self._replace_mode:
            replace_btn = wx.Button(self, label=_("Replace"))
            replace_all_btn = wx.Button(self, label=_("Replace All"))
            btn_sizer.Add(replace_btn, 0, wx.LEFT, 5)
            btn_sizer.Add(replace_all_btn, 0, wx.LEFT, 5)
            self.Bind(wx.EVT_BUTTON, self._on_replace, replace_btn)
            self.Bind(wx.EVT_BUTTON, self._on_replace_all, replace_all_btn)

        close_btn = wx.Button(self, wx.ID_CLOSE)
        btn_sizer.Add(close_btn, 0, wx.LEFT, 5)

        sizer.Add(btn_sizer, 0, wx.ALL | wx.ALIGN_RIGHT, 10)

        self.SetSizer(sizer)

        self.Bind(wx.EVT_BUTTON, self._on_find_next, find_next_btn)
        self.Bind(wx.EVT_BUTTON, self._on_find_prev, find_prev_btn)
        self.Bind(wx.EVT_BUTTON, lambda e: self.Close(), close_btn)
        self._find_text.Bind(wx.EVT_TEXT_ENTER, lambda e: self._on_find_next(None))

    def _get_flags(self):
        flags = 0
        if self._case_cb.GetValue():
            flags |= 1
        if self._whole_cb.GetValue():
            flags |= 2
        if self._wrap_cb.GetValue():
            flags |= 4
        if self._regex_cb.GetValue():
            flags |= 8
        return flags

    def _on_find_next(self, event):
        text = self._find_text.GetValue()
        if text and self._editor:
            self._editor.find(text, self._get_flags())

    def _on_find_prev(self, event):
        text = self._find_text.GetValue()
        if text and self._editor:
            self._editor.find_previous()

    def _on_replace(self, event):
        if self._replace_mode and self._editor:
            find_text = self._find_text.GetValue()
            replace_text = self._replace_text.GetValue()
            if find_text:
                self._editor.replace(find_text, replace_text, self._get_flags())

    def _on_replace_all(self, event):
        if self._replace_mode and self._editor:
            find_text = self._find_text.GetValue()
            replace_text = self._replace_text.GetValue()
            if find_text:
                count = self._editor.replace_all(find_text, replace_text, self._get_flags())
                wx.MessageBox(_("Replaced {count} occurrences").format(count=count), _("Replace All"), wx.OK | wx.ICON_INFORMATION)
