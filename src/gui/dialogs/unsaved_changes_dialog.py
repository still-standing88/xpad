import wx

ID_YES_TO_ALL = wx.NewIdRef()
ID_NO_TO_ALL = wx.NewIdRef()


class UnsavedChangesDialog(wx.Dialog):
    def __init__(self, parent, display_name, show_to_all=False):
        super().__init__(parent, title=_("Unsaved Changes"))
        self._create_ui(display_name, show_to_all)

    def _create_ui(self, display_name, show_to_all):
        sizer = wx.BoxSizer(wx.VERTICAL)
        msg = wx.StaticText(self, label=_("Save changes to {name}?").format(name=display_name))
        sizer.Add(msg, 0, wx.ALL, 15)

        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        yes_btn = wx.Button(self, wx.ID_YES, _("Yes"))
        no_btn = wx.Button(self, wx.ID_NO, _("No"))
        btn_sizer.Add(yes_btn, 0, wx.RIGHT, 5)
        btn_sizer.Add(no_btn, 0, wx.RIGHT, 5)
        if show_to_all:
            yes_all_btn = wx.Button(self, ID_YES_TO_ALL, _("Yes to All"))
            no_all_btn = wx.Button(self, ID_NO_TO_ALL, _("No to All"))
            btn_sizer.Add(yes_all_btn, 0, wx.RIGHT, 5)
            btn_sizer.Add(no_all_btn, 0, wx.RIGHT, 5)
            self.Bind(wx.EVT_BUTTON, lambda e: self.EndModal(ID_YES_TO_ALL), yes_all_btn)
            self.Bind(wx.EVT_BUTTON, lambda e: self.EndModal(ID_NO_TO_ALL), no_all_btn)
        cancel_btn = wx.Button(self, wx.ID_CANCEL, _("Cancel"))
        btn_sizer.Add(cancel_btn, 0)
        sizer.Add(btn_sizer, 0, wx.ALL | wx.ALIGN_RIGHT, 10)

        self.Bind(wx.EVT_BUTTON, lambda e: self.EndModal(wx.ID_YES), yes_btn)
        self.Bind(wx.EVT_BUTTON, lambda e: self.EndModal(wx.ID_NO), no_btn)

        self.SetSizer(sizer)
        self.Fit()
