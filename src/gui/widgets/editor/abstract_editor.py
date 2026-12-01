import wx
from abc import ABC, abstractmethod


class AbstractEditor(ABC):
    def __init__(self, parent, doc):
        self._parent = parent
        self._doc = doc
        self._modified = False

    @abstractmethod
    def get_control(self):
        pass

    @abstractmethod
    def get_text(self):
        pass

    @abstractmethod
    def set_text(self, text):
        pass

    @abstractmethod
    def get_selected_text(self):
        pass

    @abstractmethod
    def replace_selection(self, text):
        pass

    @abstractmethod
    def get_selection_start(self):
        pass

    @abstractmethod
    def get_selection_end(self):
        pass

    @abstractmethod
    def set_selection(self, start, end):
        pass

    @abstractmethod
    def get_cursor_pos(self):
        pass

    @abstractmethod
    def set_cursor_pos(self, pos):
        pass

    @abstractmethod
    def get_line_count(self):
        pass

    @abstractmethod
    def get_current_line(self):
        pass

    @abstractmethod
    def get_current_column(self):
        pass

    @abstractmethod
    def undo(self):
        pass

    @abstractmethod
    def redo(self):
        pass

    @abstractmethod
    def can_undo(self):
        pass

    @abstractmethod
    def can_redo(self):
        pass

    @abstractmethod
    def cut(self):
        pass

    @abstractmethod
    def copy(self):
        pass

    @abstractmethod
    def paste(self):
        pass

    @abstractmethod
    def select_all(self):
        pass

    @abstractmethod
    def zoom_in(self):
        pass

    @abstractmethod
    def zoom_out(self):
        pass

    @abstractmethod
    def zoom_default(self):
        pass

    @abstractmethod
    def set_word_wrap(self, wrap):
        pass

    @abstractmethod
    def get_word_wrap(self):
        pass

    @abstractmethod
    def set_readonly(self, readonly):
        pass

    @abstractmethod
    def is_readonly(self):
        pass

    @abstractmethod
    def set_modified(self, modified):
        pass

    @abstractmethod
    def is_modified(self):
        pass

    @abstractmethod
    def go_to_line(self, line):
        pass

    @abstractmethod
    def find(self, text, flags=None):
        pass

    @abstractmethod
    def find_next(self):
        pass

    @abstractmethod
    def find_previous(self):
        pass

    @abstractmethod
    def replace(self, find_text, replace_text, flags=None):
        pass

    @abstractmethod
    def replace_all(self, find_text, replace_text, flags=None):
        pass

    @abstractmethod
    def apply_settings(self):
        pass

    @abstractmethod
    def get_scroll_pos(self):
        pass

    @abstractmethod
    def set_scroll_pos(self, pos):
        pass

    def move_line_up(self):
        pass

    def move_line_down(self):
        pass

    def indent_line(self):
        pass

    def unindent_line(self):
        pass

    def duplicate_line(self):
        pass

    def delete_line(self):
        pass

    def to_uppercase(self):
        pass

    def to_lowercase(self):
        pass

    def insert_text_at_cursor(self, text):
        pass

    def get_document(self):
        return self._doc

    def set_document(self, doc):
        self._doc = doc

    def route_shortcut(self, event):
        frame = wx.GetTopLevelParent(self._ctrl)
        return hasattr(frame, "handle_shortcut") and frame.handle_shortcut(event)
