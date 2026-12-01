import wx
from core.config.key_config import KeyConfig
from gui.shell.shortcuts import parse_shortcut


ID_NEW = wx.NewIdRef()
ID_OPEN = wx.NewIdRef()
ID_SAVE = wx.NewIdRef()
ID_SAVE_AS = wx.NewIdRef()
ID_SAVE_ALL = wx.NewIdRef()
ID_CLOSE = wx.NewIdRef()
ID_CLOSE_ALL = wx.NewIdRef()
ID_REOPEN = wx.NewIdRef()
ID_HIDE = wx.NewIdRef()
ID_EXIT = wx.NewIdRef()
ID_UNDO = wx.NewIdRef()
ID_REDO = wx.NewIdRef()
ID_CUT = wx.NewIdRef()
ID_COPY = wx.NewIdRef()
ID_PASTE = wx.NewIdRef()
ID_SELECT_ALL = wx.NewIdRef()
ID_GO_TO = wx.NewIdRef()
ID_FIND = wx.NewIdRef()
ID_FIND_NEXT = wx.NewIdRef()
ID_FIND_PREV = wx.NewIdRef()
ID_FIND_REPLACE = wx.NewIdRef()
ID_INSERT_DATETIME = wx.NewIdRef()
ID_ZOOM_IN = wx.NewIdRef()
ID_ZOOM_OUT = wx.NewIdRef()
ID_ZOOM_DEFAULT = wx.NewIdRef()
ID_TOGGLE_WORDWRAP = wx.NewIdRef()
ID_TOGGLE_STATUSBAR = wx.NewIdRef()
ID_TOGGLE_PREVIEW = wx.NewIdRef()
ID_TOGGLE_MINIMAL = wx.NewIdRef()
ID_NAV_PREVIEW = wx.NewIdRef()
ID_NAV_PREVIEW_PREV = wx.NewIdRef()
ID_SETTINGS = wx.NewIdRef()
ID_HOTKEY_CONFIG = wx.NewIdRef()
ID_PROFILES = wx.NewIdRef()
ID_ABOUT = wx.NewIdRef()
ID_RELOAD_SESSION = wx.NewIdRef()
ID_CHECK_UPDATES = wx.NewIdRef()
ID_WORD_COUNT = wx.NewIdRef()

TEXT_COMMANDS = {
    "move_line_up": (wx.NewIdRef(), _("Move Line &Up")),
    "move_line_down": (wx.NewIdRef(), _("Move Line &Down")),
    "unindent_line": (wx.NewIdRef(), _("&Unindent Line")),
    "indent_line": (wx.NewIdRef(), _("&Indent Line")),
    "duplicate_line": (wx.NewIdRef(), _("D&uplicate Line")),
    "delete_line": (wx.NewIdRef(), _("De&lete Line")),
    "to_lowercase": (wx.NewIdRef(), _("&Lowercase")),
    "to_uppercase": (wx.NewIdRef(), _("U&ppercase")),
    "trim_trailing_whitespace": (wx.NewIdRef(), _("&Trim Trailing Whitespace")),
    "sort_lines": (wx.NewIdRef(), _("&Sort Lines")),
    "remove_duplicate_lines": (wx.NewIdRef(), _("&Remove Duplicate Lines")),
}
TEXT_COMMAND_IDS = {command_id: action for action, (command_id, label) in TEXT_COMMANDS.items()}


class MenuBar(wx.MenuBar):
    def __init__(self, parent):
        super().__init__()
        self._parent = parent
        self._key_config = KeyConfig.get_instance()
        self.shortcut_actions = {}
        self._shortcut_items = {}
        self._build_file_menu()
        self._build_edit_menu()
        self._build_view_menu()
        self._build_options_menu()
        self._build_about_menu()
        self.refresh_shortcuts()

    def _add(self, menu, item_id, label, category, action, check=False):
        item = menu.AppendCheckItem(item_id, label) if check else menu.Append(item_id, label)
        self.shortcut_actions[category, action] = wx.MenuItem.GetLabelText(label)
        self._shortcut_items[category, action] = (item, label)

    def refresh_shortcuts(self):
        self.bindings = {}
        self.action_shortcuts = {}
        for (category, action), (item, label) in self._shortcut_items.items():
            try:
                shortcut = parse_shortcut(self._key_config.get(category, action))
            except ValueError:
                shortcut = None
            if shortcut and shortcut not in self.bindings:
                self.bindings[shortcut] = item.GetId()
                self.action_shortcuts[category, action] = shortcut
                # An inline hint leaves registration to the frame's keyboard hook.
                item.SetItemLabel(f"{label}    ({shortcut})")
            else:
                item.SetItemLabel(label)

    def _build_file_menu(self):
        menu = wx.Menu()
        self._add(menu, ID_NEW, _("&New"), "file", "new")
        self._add(menu, ID_OPEN, _("&Open..."), "file", "open")
        menu.AppendSeparator()
        self._add(menu, ID_SAVE, _("&Save"), "file", "save")
        self._add(menu, ID_SAVE_AS, _("Save &As..."), "file", "save_as")
        self._add(menu, ID_SAVE_ALL, _("Save A&ll"), "file", "save_all")
        menu.AppendSeparator()
        self._add(menu, ID_CLOSE, _("&Close"), "file", "close")
        self._add(menu, ID_CLOSE_ALL, _("Close &All"), "file", "close_all")
        self._add(menu, ID_REOPEN, _("&Reopen Closed Tab"), "file", "reopen_closed")
        menu.AppendSeparator()
        self._add(menu, ID_HIDE, _("&Hide to Tray"), "file", "hide")
        self._add(menu, ID_EXIT, _("E&xit"), "file", "exit")
        self.Append(menu, _("&File"))

    def _build_edit_menu(self):
        menu = wx.Menu()
        self._add(menu, ID_UNDO, _("&Undo"), "edit", "undo")
        self._add(menu, ID_REDO, _("&Redo"), "edit", "redo")
        menu.AppendSeparator()
        self._add(menu, ID_CUT, _("Cu&t"), "edit", "cut")
        self._add(menu, ID_COPY, _("&Copy"), "edit", "copy")
        self._add(menu, ID_PASTE, _("&Paste"), "edit", "paste")
        menu.AppendSeparator()
        self._add(menu, ID_SELECT_ALL, _("Select &All"), "edit", "select_all")
        menu.AppendSeparator()
        find_menu = wx.Menu()
        self._add(find_menu, ID_FIND_NEXT, _("Find &Next"), "edit", "find_next")
        self._add(find_menu, ID_FIND_PREV, _("Find &Previous"), "edit", "find_previous")
        menu.AppendSubMenu(find_menu, _("&Find"))
        self._add(menu, ID_FIND, _("&Find..."), "edit", "find")
        self._add(menu, ID_FIND_REPLACE, _("Find and &Replace..."), "edit", "find_replace")
        menu.AppendSeparator()
        self._add(menu, ID_GO_TO, _("&Go to Line..."), "edit", "go_to")
        menu.AppendSeparator()
        self._add(menu, ID_INSERT_DATETIME, _("Insert &Time/Date"), "edit", "insert_time_date")
        self._add(menu, ID_WORD_COUNT, _("&Word Count..."), "edit", "word_count")
        transforms = wx.Menu()
        for action, (item_id, label) in TEXT_COMMANDS.items():
            self._add(transforms, item_id, label, "extra", action)
        menu.AppendSubMenu(transforms, _("&Transform Text"))
        self.Append(menu, _("&Edit"))

    def _build_view_menu(self):
        menu = wx.Menu()
        zoom_menu = wx.Menu()
        self._add(zoom_menu, ID_ZOOM_IN, _("Zoom &In"), "view", "zoom_in")
        self._add(zoom_menu, ID_ZOOM_OUT, _("Zoom &Out"), "view", "zoom_out")
        self._add(zoom_menu, ID_ZOOM_DEFAULT, _("Zoom &Default"), "view", "zoom_default")
        menu.AppendSubMenu(zoom_menu, _("&Zoom"))
        self._add(menu, ID_TOGGLE_WORDWRAP, _("Word &Wrap"), "view", "toggle_word_wrap")
        self._add(menu, ID_TOGGLE_STATUSBAR, _("&Status Bar"), "view", "toggle_statusbar")
        self._add(menu, ID_TOGGLE_PREVIEW, _("&Preview Pane"), "view", "toggle_preview", check=True)
        self._add(menu, ID_TOGGLE_MINIMAL, _("&Minimal UI"), "view", "toggle_minimal_ui", check=True)
        self._add(menu, ID_NAV_PREVIEW, _("Go to &Preview/Editor"), "view", "navigate_preview")
        self._add(menu, ID_NAV_PREVIEW_PREV, _("Go to Previous &Pane"), "view", "navigate_preview_reverse")
        self.Append(menu, _("&View"))

    def _build_options_menu(self):
        menu = wx.Menu()
        self._add(menu, ID_SETTINGS, _("&Settings"), "options", "settings")
        self._add(menu, ID_HOTKEY_CONFIG, _("&Manage Hotkeys"), "options", "hotkey_config")
        self._add(menu, ID_PROFILES, _("Auto&complete Profiles"), "options", "profiles")
        menu.AppendSeparator()
        self._add(menu, ID_RELOAD_SESSION, _("&Reload Session"), "session", "reload_session")
        self.Append(menu, _("&Options"))

    def _build_about_menu(self):
        menu = wx.Menu()
        self._add(menu, ID_CHECK_UPDATES, _("Check for &Updates..."), "help", "check_updates")
        self._add(menu, ID_ABOUT, _("&About"), "help", "about")
        self.Append(menu, _("&About"))

    def bind_events(self, handler):
        for item, label in self._shortcut_items.values():
            self._parent.Bind(wx.EVT_MENU, handler, id=item.GetId())
