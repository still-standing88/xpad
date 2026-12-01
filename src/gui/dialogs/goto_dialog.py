import wx


class GoToDialog(wx.Dialog):
    def __init__(self, parent, editor):
        super().__init__(parent, title=_("Go to Line"), size=(300, 150))
        self._editor = editor
        self._create_ui()

    def _create_ui(self):
        sizer = wx.BoxSizer(wx.VERTICAL)

        line_count = self._editor.get_line_count() if self._editor else 1
        info = wx.StaticText(self, label=_("Line number (1-{count}):").format(count=line_count))
        sizer.Add(info, 0, wx.ALL, 10)

        self._line_text = wx.TextCtrl(self, value="1")
        self._line_text.SetName(_("Line number, 1 to {count}").format(count=line_count))
        sizer.Add(self._line_text, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)

        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        ok_btn = wx.Button(self, wx.ID_OK, _("Go To"))
        cancel_btn = wx.Button(self, wx.ID_CANCEL)
        btn_sizer.Add(ok_btn)
        btn_sizer.Add(cancel_btn, 0, wx.LEFT, 5)
        sizer.Add(btn_sizer, 0, wx.ALL | wx.ALIGN_RIGHT, 10)

        self.SetSizer(sizer)

        self.Bind(wx.EVT_BUTTON, self._on_ok, ok_btn)

    def _on_ok(self, event):
        try:
            line = int(self._line_text.GetValue())
            if self._editor:
                self._editor.go_to_line(line)
            self.EndModal(wx.ID_OK)
        except ValueError:
            wx.MessageBox(_("Please enter a valid line number"), _("Invalid Input"), wx.OK | wx.ICON_WARNING)
