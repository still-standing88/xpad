import wx
import wx.adv
from app_info import APP_NAME


class SystemTrayIcon(wx.adv.TaskBarIcon):
    def __init__(self, frame):
        super().__init__()
        self._frame = frame
        self._create_icon()
        self._create_menu()

    def _create_icon(self):
        bmp = wx.Bitmap(16, 16)
        dc = wx.MemoryDC(bmp)
        dc.SetBackground(wx.Brush(wx.Colour(0, 120, 212)))
        dc.Clear()
        dc.SetTextForeground(wx.WHITE)
        font = wx.Font(9, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD)
        dc.SetFont(font)
        dc.DrawText("X", 4, 0)
        dc.SelectObject(wx.NullBitmap)
        icon = wx.Icon(bmp)
        self.SetIcon(icon, APP_NAME)

    def _create_menu(self):
        self.Bind(wx.adv.EVT_TASKBAR_RIGHT_UP, self._on_right_click)

    def _on_right_click(self, event):
        menu = wx.Menu()
        show_item = menu.Append(wx.ID_ANY, _("Show"))
        exit_item = menu.Append(wx.ID_EXIT, _("Exit"))
        self.Bind(wx.EVT_MENU, self._on_show, show_item)
        self.Bind(wx.EVT_MENU, self._on_exit, exit_item)
        self.PopupMenu(menu)

    def _on_show(self, event):
        if self._frame:
            self._frame.Iconize(False)
            self._frame.Show(True)
            self._frame.Raise()

    def _on_exit(self, event):
        if self._frame:
            self._frame.Close(True)
