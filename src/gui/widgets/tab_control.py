import wx
from core.models.document import Document


class TabControl(wx.Notebook):
    def __init__(self, parent, close_confirm_callback=None, on_closed_callback=None):
        super().__init__(parent, style=wx.NB_TOP | wx.NB_MULTILINE)
        self.SetName(_("Open documents"))
        self._tabs = []
        self._close_confirm_callback = close_confirm_callback
        self._on_closed_callback = on_closed_callback
        self.Bind(wx.EVT_NOTEBOOK_PAGE_CHANGED, self._on_page_changed)
        self.Bind(wx.EVT_MIDDLE_UP, self._on_middle_click)

    def _on_page_changed(self, event):
        event.Skip()

    def _on_middle_click(self, event):
        idx, flags = self.HitTest(event.GetPosition())
        if idx == wx.NOT_FOUND:
            event.Skip()
            return
        self.close_tab(idx)

    def close_tab(self, index):
        if self._close_confirm_callback and not self._close_confirm_callback(index):
            return False
        if self._on_closed_callback:
            self._on_closed_callback(index)
        self.remove_tab(index)
        return True

    def add_tab(self, panel, title, doc=None):
        self.AddPage(panel, title)
        self._tabs.append({"panel": panel, "doc": doc, "title": title})
        self.SetSelection(self.GetPageCount() - 1)

    def remove_tab(self, index):
        if 0 <= index < self.GetPageCount():
            self.RemovePage(index)
            if index < len(self._tabs):
                self._tabs.pop(index)

    def get_current_index(self):
        return self.GetSelection()

    def set_current_index(self, index):
        if 0 <= index < self.GetPageCount():
            self.SetSelection(index)

    def get_tab_count(self):
        return self.GetPageCount()

    def get_tab_doc(self, index):
        if 0 <= index < len(self._tabs):
            return self._tabs[index].get("doc")
        return None

    def set_tab_doc(self, index, doc):
        if 0 <= index < len(self._tabs):
            self._tabs[index]["doc"] = doc

    def set_tab_title(self, index, title):
        if 0 <= index < self.GetPageCount():
            self.SetPageText(index, title)
            if index < len(self._tabs):
                self._tabs[index]["title"] = title

    def get_tab_title(self, index):
        if 0 <= index < self.GetPageCount():
            return self.GetPageText(index)
        return ""

    def get_tab_panel(self, index):
        if 0 <= index < self.GetPageCount():
            return self.GetPage(index)
        return None
