import wx


class ToolBar(wx.ToolBar):
    def __init__(self, parent):
        super().__init__(parent, style=wx.TB_HORIZONTAL | wx.TB_FLAT | wx.TB_TEXT)
        self._parent = parent
        self._build()

    def _build(self):
        new_bmp = wx.ArtProvider.GetBitmap(wx.ART_NEW, wx.ART_TOOLBAR, (16, 16))
        open_bmp = wx.ArtProvider.GetBitmap(wx.ART_FILE_OPEN, wx.ART_TOOLBAR, (16, 16))
        save_bmp = wx.ArtProvider.GetBitmap(wx.ART_FILE_SAVE, wx.ART_TOOLBAR, (16, 16))
        undo_bmp = wx.ArtProvider.GetBitmap(wx.ART_UNDO, wx.ART_TOOLBAR, (16, 16))
        redo_bmp = wx.ArtProvider.GetBitmap(wx.ART_REDO, wx.ART_TOOLBAR, (16, 16))
        cut_bmp = wx.ArtProvider.GetBitmap(wx.ART_CUT, wx.ART_TOOLBAR, (16, 16))
        copy_bmp = wx.ArtProvider.GetBitmap(wx.ART_COPY, wx.ART_TOOLBAR, (16, 16))
        paste_bmp = wx.ArtProvider.GetBitmap(wx.ART_PASTE, wx.ART_TOOLBAR, (16, 16))
        find_bmp = wx.ArtProvider.GetBitmap(wx.ART_FIND, wx.ART_TOOLBAR, (16, 16))

        self.AddTool(wx.ID_NEW, _("New"), new_bmp, shortHelp=_("New File"))
        self.AddTool(wx.ID_OPEN, _("Open"), open_bmp, shortHelp=_("Open File"))
        self.AddTool(wx.ID_SAVE, _("Save"), save_bmp, shortHelp=_("Save File"))
        self.AddSeparator()
        self.AddTool(wx.ID_UNDO, _("Undo"), undo_bmp, shortHelp=_("Undo"))
        self.AddTool(wx.ID_REDO, _("Redo"), redo_bmp, shortHelp=_("Redo"))
        self.AddSeparator()
        self.AddTool(wx.ID_CUT, _("Cut"), cut_bmp, shortHelp=_("Cut"))
        self.AddTool(wx.ID_COPY, _("Copy"), copy_bmp, shortHelp=_("Copy"))
        self.AddTool(wx.ID_PASTE, _("Paste"), paste_bmp, shortHelp=_("Paste"))
        self.AddSeparator()
        self.AddTool(wx.ID_FIND, _("Find"), find_bmp, shortHelp=_("Find"))
        self.Realize()
