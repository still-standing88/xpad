import wx
import re
from gui.widgets.editor.abstract_editor import AbstractEditor
from core.config.settings import Settings


class BasicEditor(AbstractEditor):
    def __init__(self, parent, doc):
        super().__init__(parent, doc)
        self._settings = Settings.get_instance()
        self._find_text = ""
        self._find_flags = 0
        self._last_find_pos = -1
        self._create_control()

    def _create_control(self):
        style = wx.TE_MULTILINE | wx.TE_PROCESS_TAB | wx.TE_RICH2
        if not self._settings.get("editor", "word_wrap", False):
            style |= wx.HSCROLL
        self._ctrl = wx.TextCtrl(self._parent, style=style)
        self._ctrl.SetName(_("Text editor"))
        self._setup_font()
        self._ctrl.DiscardEdits()
        self._ctrl.Bind(wx.EVT_TEXT, self._on_text_changed)
        self._ctrl.Bind(wx.EVT_KEY_DOWN, self._on_key_down)

    def _on_key_down(self, event):
        if not self.route_shortcut(event):
            event.Skip()

    def _setup_font(self):
        font_family = self._settings.get("editor", "font_family", "Consolas")
        font_size = self._settings.get("editor", "font_size", 10)
        zoom = self._settings.get("editor", "zoom_level", 0)
        font = wx.Font(font_size + zoom, wx.FONTFAMILY_MODERN, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL, faceName=font_family)
        self._ctrl.SetFont(font)
        attr = wx.TextAttr()
        attr.SetFont(font)
        fg = wx.Colour(0, 0, 0)
        bg = wx.Colour(255, 255, 255)
        attr.SetTextColour(fg)
        attr.SetBackgroundColour(bg)
        self._ctrl.SetDefaultStyle(attr)

    def _on_text_changed(self, event):
        self._modified = True
        event.Skip()

    def get_control(self):
        return self._ctrl

    def get_text(self):
        return self._ctrl.GetValue()

    def set_text(self, text):
        self._ctrl.ChangeValue(text)
        self._ctrl.DiscardEdits()
        self._modified = False

    def get_selected_text(self):
        return self._ctrl.GetStringSelection()

    def replace_selection(self, text):
        if self._ctrl.CanPaste() or self._ctrl.HasSelection():
            start, end = self._ctrl.GetSelection()
            self._ctrl.Replace(start, end, text)

    def get_selection_start(self):
        return self._ctrl.GetInsertionPoint()

    def get_selection_end(self):
        start, end = self._ctrl.GetSelection()
        return end

    def set_selection(self, start, end):
        self._ctrl.SetSelection(start, end)

    def get_cursor_pos(self):
        return self._ctrl.GetInsertionPoint()

    def set_cursor_pos(self, pos):
        self._ctrl.SetInsertionPoint(pos)

    def get_line_count(self):
        return self._ctrl.GetNumberOfLines()

    def get_current_line(self):
        pos = self._ctrl.GetInsertionPoint()
        ok, col, line = self._ctrl.PositionToXY(pos)
        return line

    def get_current_column(self):
        pos = self._ctrl.GetInsertionPoint()
        ok, col, line = self._ctrl.PositionToXY(pos)
        return col

    def undo(self):
        self._ctrl.Undo()

    def redo(self):
        self._ctrl.Redo()

    def can_undo(self):
        return self._ctrl.CanUndo()

    def can_redo(self):
        return self._ctrl.CanRedo()

    def cut(self):
        self._ctrl.Cut()

    def copy(self):
        self._ctrl.Copy()

    def paste(self):
        self._ctrl.Paste()

    def select_all(self):
        self._ctrl.SelectAll()

    def zoom_in(self):
        current = self._settings.get("editor", "zoom_level", 0)
        self._settings.set("editor", "zoom_level", current + 1)
        self._setup_font()

    def zoom_out(self):
        current = self._settings.get("editor", "zoom_level", 0)
        self._settings.set("editor", "zoom_level", current - 1)
        self._setup_font()

    def zoom_default(self):
        self._settings.set("editor", "zoom_level", 0)
        self._setup_font()

    def set_word_wrap(self, wrap):
        text = self._ctrl.GetValue()
        insertion = self._ctrl.GetInsertionPoint()
        sel_start, sel_end = self._ctrl.GetSelection()
        modified = self._modified
        sizer = self._parent.GetSizer()
        old_ctrl = self._ctrl

        style = wx.TE_MULTILINE | wx.TE_PROCESS_TAB | wx.TE_RICH2
        if not wrap:
            style |= wx.HSCROLL
        self._ctrl = wx.TextCtrl(self._parent, style=style)
        self._ctrl.SetName(_("Text editor"))
        self._ctrl.Bind(wx.EVT_TEXT, self._on_text_changed)
        self._ctrl.Bind(wx.EVT_KEY_DOWN, self._on_key_down)
        self._setup_font()
        self._ctrl.ChangeValue(text)
        self._ctrl.SetInsertionPoint(insertion)
        self._ctrl.SetSelection(sel_start, sel_end)
        self._ctrl.DiscardEdits()
        self._modified = modified

        if sizer:
            sizer.Replace(old_ctrl, self._ctrl)
            sizer.Layout()
        old_ctrl.Destroy()

    def get_word_wrap(self):
        return not self._ctrl.HasFlag(wx.HSCROLL)

    def set_readonly(self, readonly):
        self._ctrl.SetEditable(not readonly)

    def is_readonly(self):
        return not self._ctrl.IsEditable()

    def set_modified(self, modified):
        self._modified = modified
        if not modified:
            self._ctrl.DiscardEdits()

    def is_modified(self):
        return self._modified or self._ctrl.IsModified()

    def go_to_line(self, line):
        if line < 0:
            line = 0
        total = self._ctrl.GetNumberOfLines()
        if line >= total:
            line = total - 1
        pos = self._ctrl.XYToPosition(0, line)
        if pos >= 0:
            self._ctrl.SetInsertionPoint(pos)
            self._ctrl.ShowPosition(pos)

    def find(self, text, flags=None):
        if not text:
            return False
        self._find_text = text
        self._find_flags = flags or 0
        content = self._ctrl.GetValue()
        start = self._ctrl.GetInsertionPoint()
        search_in = content[start:]
        if not (self._find_flags & 1):
            search_in = search_in.lower()
            text = text.lower()
        idx = search_in.find(text)
        if idx >= 0:
            abs_idx = start + idx
            self._ctrl.SetSelection(abs_idx, abs_idx + len(text))
            self._last_find_pos = abs_idx + len(text)
            return True
        if self._find_flags & 4:
            search_in = content[:start]
            if not (self._find_flags & 1):
                search_in = search_in.lower()
            idx = search_in.find(text)
            if idx >= 0:
                self._ctrl.SetSelection(idx, idx + len(text))
                self._last_find_pos = idx + len(text)
                return True
        return False

    def find_next(self):
        if self._find_text:
            return self.find(self._find_text, self._find_flags)
        return False

    def find_previous(self):
        if not self._find_text:
            return False
        content = self._ctrl.GetValue()
        start = self._ctrl.GetInsertionPoint()
        search_in = content[:start]
        text = self._find_text
        if not (self._find_flags & 1):
            search_in = search_in.lower()
            text = text.lower()
        idx = search_in.rfind(text)
        if idx >= 0:
            self._ctrl.SetSelection(idx, idx + len(text))
            return True
        if self._find_flags & 4:
            search_in = content[start:]
            if not (self._find_flags & 1):
                search_in = search_in.lower()
            idx = search_in.rfind(text)
            if idx >= 0:
                abs_idx = start + idx
                self._ctrl.SetSelection(abs_idx, abs_idx + len(text))
                return True
        return False

    def replace(self, find_text, replace_text, flags=None):
        sel = self._ctrl.GetStringSelection()
        case_match = True
        if flags and not (flags & 1):
            case_match = sel.lower() == find_text.lower()
        else:
            case_match = sel == find_text
        if case_match and sel:
            start, end = self._ctrl.GetSelection()
            self._ctrl.Replace(start, end, replace_text)
            return True
        return self.find(find_text, flags)

    def replace_all(self, find_text, replace_text, flags=None):
        content = self._ctrl.GetValue()
        if not find_text:
            return 0
        case_sensitive = flags and (flags & 1)
        if case_sensitive:
            new_content = content.replace(find_text, replace_text)
        else:
            pattern = re.compile(re.escape(find_text), re.IGNORECASE)
            new_content = pattern.sub(replace_text, content)
        count = len(content) - len(new_content.replace(replace_text, ""))
        if replace_text:
            count = count // max(len(replace_text) - len(find_text) + len(find_text), 1)
        else:
            count = content.lower().count(find_text.lower()) if not case_sensitive else content.count(find_text)
        self._ctrl.ChangeValue(new_content)
        self._modified = True
        return count

    def apply_settings(self):
        self._setup_font()

    def get_scroll_pos(self):
        return self._ctrl.GetInsertionPoint()

    def set_scroll_pos(self, pos):
        self._ctrl.SetInsertionPoint(pos)

    def insert_text_at_cursor(self, text):
        self._ctrl.WriteText(text)

    def move_line_up(self):
        line = self.get_current_line()
        if line <= 0:
            return
        pos = self._ctrl.XYToPosition(0, line)
        next_pos = self._ctrl.XYToPosition(0, line + 1)
        if next_pos < 0:
            next_pos = self._ctrl.GetLastPosition()
        line_text = self._ctrl.GetRange(pos, next_pos)
        prev_pos = self._ctrl.XYToPosition(0, line - 1)
        prev_end = pos
        prev_text = self._ctrl.GetRange(prev_pos, prev_end)
        self._ctrl.Replace(prev_pos, next_pos, line_text + prev_text)
        new_pos = self._ctrl.XYToPosition(0, line - 1)
        self._ctrl.SetInsertionPoint(new_pos)

    def move_line_down(self):
        line = self.get_current_line()
        total = self._ctrl.GetNumberOfLines()
        if line >= total - 1:
            return
        pos = self._ctrl.XYToPosition(0, line)
        next_pos = self._ctrl.XYToPosition(0, line + 1)
        next_next = self._ctrl.XYToPosition(0, line + 2)
        if next_next < 0:
            next_next = self._ctrl.GetLastPosition()
        line_text = self._ctrl.GetRange(pos, next_pos)
        next_text = self._ctrl.GetRange(next_pos, next_next)
        self._ctrl.Replace(pos, next_next, next_text + line_text)
        new_pos = self._ctrl.XYToPosition(0, line + 1)
        self._ctrl.SetInsertionPoint(new_pos)

    def indent_line(self):
        line = self.get_current_line()
        pos = self._ctrl.XYToPosition(0, line)
        use_tabs = self._settings.get("editor", "use_tabs", False)
        tab_width = self._settings.get("editor", "tab_width", 4)
        indent = "\t" if use_tabs else " " * tab_width
        self._ctrl.SetInsertionPoint(pos)
        self._ctrl.WriteText(indent)

    def unindent_line(self):
        line = self.get_current_line()
        pos = self._ctrl.XYToPosition(0, line)
        next_pos = self._ctrl.XYToPosition(0, line + 1)
        if next_pos < 0:
            next_pos = self._ctrl.GetLastPosition()
        line_text = self._ctrl.GetRange(pos, next_pos)
        use_tabs = self._settings.get("editor", "use_tabs", False)
        tab_width = self._settings.get("editor", "tab_width", 4)
        if use_tabs and line_text.startswith("\t"):
            self._ctrl.Replace(pos, pos + 1, "")
        elif line_text.startswith(" " * tab_width):
            self._ctrl.Replace(pos, pos + tab_width, "")
        elif line_text.startswith("  "):
            self._ctrl.Replace(pos, pos + 2, "")
        elif line_text.startswith(" "):
            self._ctrl.Replace(pos, pos + 1, "")

    def duplicate_line(self):
        line = self.get_current_line()
        pos = self._ctrl.XYToPosition(0, line)
        next_pos = self._ctrl.XYToPosition(0, line + 1)
        if next_pos < 0:
            next_pos = self._ctrl.GetLastPosition()
        line_text = self._ctrl.GetRange(pos, next_pos)
        self._ctrl.SetInsertionPoint(next_pos)
        self._ctrl.WriteText(line_text)

    def delete_line(self):
        line = self.get_current_line()
        pos = self._ctrl.XYToPosition(0, line)
        next_pos = self._ctrl.XYToPosition(0, line + 1)
        if next_pos < 0:
            next_pos = self._ctrl.GetLastPosition()
        self._ctrl.Replace(pos, next_pos, "")

    def to_uppercase(self):
        sel = self._ctrl.GetStringSelection()
        if sel:
            start, end = self._ctrl.GetSelection()
            self._ctrl.Replace(start, end, sel.upper())

    def to_lowercase(self):
        sel = self._ctrl.GetStringSelection()
        if sel:
            start, end = self._ctrl.GetSelection()
            self._ctrl.Replace(start, end, sel.lower())
