import wx
from core.config.settings import Settings


class StatusBar:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self._bar = None
        self._fields = {}

    def create(self, parent):
        self._bar = wx.StatusBar(parent, style=wx.STB_SIZEGRIP)
        self._bar.SetFieldsCount(5)
        self._bar.SetStatusWidths([200, 100, 100, 150, -1])
        self._fields = {
            "file_info": 0,
            "line_col": 1,
            "encoding": 2,
            "selection": 3,
            "status": 4,
        }
        return self._bar

    def get_bar(self):
        return self._bar

    def update_file_info(self, text):
        if self._bar:
            self._bar.SetStatusText(text, self._fields.get("file_info", 0))

    def update_line_col(self, line, col):
        if self._bar:
            self._bar.SetStatusText(_("Ln {line}, Col {col}").format(line=line, col=col), self._fields.get("line_col", 1))

    def update_encoding(self, encoding):
        if self._bar:
            self._bar.SetStatusText(encoding, self._fields.get("encoding", 2))

    def update_selection(self, text):
        if self._bar:
            self._bar.SetStatusText(text, self._fields.get("selection", 3))

    def update_status(self, text):
        if self._bar:
            self._bar.SetStatusText(text, self._fields.get("status", 4))

    def show(self):
        if self._bar:
            self._bar.Show()

    def hide(self):
        if self._bar:
            self._bar.Hide()

    def is_visible(self):
        if self._bar:
            return self._bar.IsShown()
        return False
