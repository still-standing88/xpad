import wx

from core.config.key_config import KeyConfig
from gui.shell.shortcuts import captured_shortcut, parse_shortcut


class KeyConfigDialog(wx.Dialog):
    def __init__(self, parent, actions, on_apply):
        super().__init__(parent, title=_("Keyboard Shortcuts"), size=(760, 545),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.SetMinSize((590, 440))
        self._config = KeyConfig.get_instance()
        self._draft = self._config.get_all()
        self._actions = actions
        self._on_apply = on_apply
        self._current = None
        self._capturing = False
        self._updating_list = False
        self._visible_actions = []
        self._categories = {
            "file": _("File"), "edit": _("Edit"), "view": _("View"), "options": _("Options"),
            "session": _("Session"), "extra": _("Transform Text"), "help": _("Help"),
        }
        self._create_ui()
        self._refresh()
        self._search.SetFocus()

    def _create_ui(self):
        layout = wx.BoxSizer(wx.VERTICAL)
        self._search = wx.SearchCtrl(self)
        self._search.SetDescriptiveText(_("Filter by command, category, or shortcut"))
        self._search.SetName(_("Filter shortcuts"))
        layout.Add(self._search, 0, wx.EXPAND | wx.ALL, 10)
        self._list = wx.ListCtrl(self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self._list.SetName(_("Shortcut commands"))
        for title, width in ((_("Command"), 265), (_("Category"), 130),
                             (_("Shortcut"), 140), (_("State"), 100)):
            self._list.AppendColumn(title, width=self.FromDIP(width))
        layout.Add(self._list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)

        editor = wx.BoxSizer(wx.HORIZONTAL)
        self._shortcut = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER)
        self._shortcut.SetName(_("Shortcut"))
        editor.Add(self._shortcut, 1, wx.ALIGN_CENTER_VERTICAL)
        self._capture = wx.Button(self, label=_("Capture key"))
        self._set = wx.Button(self, label=_("Set"))
        self._clear = wx.Button(self, label=_("Clear"))
        self._enabled = wx.CheckBox(self, label=_("Enabled"))
        for control in (self._capture, self._set, self._clear, self._enabled):
            editor.Add(control, 0, wx.LEFT | wx.ALIGN_CENTER_VERTICAL, 8)
        layout.Add(editor, 0, wx.EXPAND | wx.ALL, 10)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        reset = wx.Button(self, label=_("Reset to Defaults"))
        apply = wx.Button(self, wx.ID_APPLY)
        ok = wx.Button(self, wx.ID_OK)
        cancel = wx.Button(self, wx.ID_CANCEL)
        buttons.Add(reset)
        buttons.AddStretchSpacer()
        for button in (ok, apply, cancel):
            buttons.Add(button, 0, wx.LEFT, 8)
        layout.Add(buttons, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        self.SetSizer(layout)

        self._search.Bind(wx.EVT_TEXT, self._on_filter)
        self._list.Bind(wx.EVT_LIST_ITEM_SELECTED, self._on_select)
        self._list.Bind(wx.EVT_LIST_ITEM_ACTIVATED, self._start_capture)
        self._list.Bind(wx.EVT_KEY_DOWN, self._on_list_key)
        self._shortcut.Bind(wx.EVT_TEXT_ENTER, self._on_set)
        self._shortcut.Bind(wx.EVT_KEY_DOWN, self._on_capture_key)
        self._shortcut.Bind(wx.EVT_KILL_FOCUS, self._on_capture_blur)
        self.Bind(wx.EVT_CHAR_HOOK, self._on_capture_key)
        self._enabled.Bind(wx.EVT_CHECKBOX, self._toggle)
        self._capture.Bind(wx.EVT_BUTTON, self._start_capture)
        self._set.Bind(wx.EVT_BUTTON, self._on_set)
        self._clear.Bind(wx.EVT_BUTTON, self._on_clear)
        reset.Bind(wx.EVT_BUTTON, self._reset)
        apply.Bind(wx.EVT_BUTTON, self._apply)
        ok.Bind(wx.EVT_BUTTON, self._ok)

    def _read(self, action):
        category, command = action
        text = self._draft[category][command]
        enabled = ".".join(action) not in self._draft["_disabled"]
        return text, enabled

    def _write(self, action, text, enabled):
        category, command = action
        self._draft[category][command] = text
        disabled = set(self._draft["_disabled"])
        if enabled:
            disabled.discard(".".join(action))
        else:
            disabled.add(".".join(action))
        self._draft["_disabled"] = sorted(disabled)

    def _refresh(self, selected=None):
        query = self._search.GetValue().strip().casefold()
        registered = set()
        rows = []
        for action, label in self._actions.items():
            text, enabled = self._read(action)
            category = self._categories[action[0]]
            state = self._binding_state(text, enabled, registered)
            if query in f"{label} {category} {text}".casefold():
                rows.append((action, label, category, text or _("Unassigned"), state))

        visible = [row[0] for row in rows]
        rebuild = visible != self._visible_actions
        current = selected if selected in visible else next(iter(visible), None)
        self._updating_list = True
        self._list.Freeze()
        try:
            if rebuild:
                self._list.DeleteAllItems()
            for index, (_action, label, category, text, state) in enumerate(rows):
                if rebuild:
                    self._list.InsertItem(index, label)
                    self._list.SetItem(index, 1, category)
                self._list.SetItem(index, 2, text)
                self._list.SetItem(index, 3, state)
            self._visible_actions = visible
            self._select(current)
            if current is not None:
                index = visible.index(current)
                if self._list.GetFirstSelected() != index:
                    self._focus_row(index)
                if rebuild:
                    self._list.EnsureVisible(index)
        finally:
            self._list.Thaw()
            self._updating_list = False

    def _focus_row(self, index):
        state = wx.LIST_STATE_SELECTED | wx.LIST_STATE_FOCUSED
        self._list.SetItemState(index, state, state)

    @staticmethod
    def _binding_state(text, enabled, registered):
        if not text:
            return ""
        if not enabled:
            return _("Disabled")
        try:
            shortcut = parse_shortcut(text)
        except ValueError:
            return _("Invalid")
        if shortcut in registered:
            return _("Conflict")
        registered.add(shortcut)
        return _("Enabled")

    def _on_filter(self, event):
        if self._commit_field():
            self._refresh(self._current)

    def _select(self, action):
        self._current = action
        self._capturing = False
        text, enabled = self._read(action) if action else ("", False)
        self._shortcut.ChangeValue(text)
        self._enabled.SetValue(enabled)
        self._shortcut.SetHint(_("For example, Ctrl+Shift+K"))
        for control in (self._shortcut, self._capture, self._set, self._clear, self._enabled):
            control.Enable(action is not None)

    def _on_select(self, event):
        index = event.GetIndex()
        if self._updating_list or not 0 <= index < len(self._visible_actions):
            return
        if index != self._list.GetFirstSelected():
            return
        action = self._visible_actions[index]
        if action == self._current:
            return
        previous = self._current
        old_binding = self._read(previous) if previous is not None else None
        if not self._commit_field():
            self._updating_list = True
            try:
                self._focus_row(self._visible_actions.index(previous))
            finally:
                self._updating_list = False
            return
        if previous is not None and self._read(previous) != old_binding:
            self._refresh(action)
        else:
            self._select(action)

    def _on_list_key(self, event):
        if self._current and event.GetKeyCode() == wx.WXK_DELETE:
            self._on_clear(None)
        elif self._current and event.GetKeyCode() == wx.WXK_SPACE:
            self._enabled.SetValue(not self._enabled.GetValue())
            self._toggle(None)
        else:
            event.Skip()

    def _start_capture(self, event):
        if not self._current:
            return
        self._capturing = True
        self._shortcut.ChangeValue("")
        self._shortcut.SetHint(_("Press a shortcut, or Esc to cancel"))
        self._shortcut.SetFocus()

    def _on_capture_blur(self, event):
        if self._capturing:
            self._select(self._current)
        event.Skip()

    def _on_capture_key(self, event):
        if not self._capturing:
            event.Skip()
            return
        if event.GetKeyCode() == wx.WXK_ESCAPE and not event.HasAnyModifiers():
            self._select(self._current)
            return
        try:
            shortcut = captured_shortcut(event)
        except ValueError as error:
            self._shortcut.SetHint(str(error))
            return
        if shortcut:
            self._capturing = False
            self._shortcut.ChangeValue(str(shortcut))
            self._enabled.SetValue(True)
            self._on_set(None)

    def _error(self, message):
        wx.MessageBox(message, _("Keyboard Shortcuts"), wx.OK | wx.ICON_WARNING, self)

    def _commit_field(self):
        if not self._current or self._capturing:
            return True
        value = self._shortcut.GetValue()
        old_text, old_enabled = self._read(self._current)
        enabled = self._enabled.GetValue()
        if value == old_text and (enabled == old_enabled or not enabled):
            self._write(self._current, value, enabled)
            return True
        try:
            shortcut = parse_shortcut(value)
        except ValueError as error:
            self._error(str(error))
            return False
        text = str(shortcut) if shortcut else ""
        if shortcut and enabled and (text != old_text or not old_enabled):
            for action, label in self._actions.items():
                if action == self._current:
                    continue
                other_text, other_enabled = self._read(action)
                try:
                    conflict = other_enabled and shortcut == parse_shortcut(other_text)
                except ValueError:
                    conflict = False
                if conflict:
                    self._error(_("{shortcut} is already assigned to {command}.").format(
                        shortcut=shortcut, command=label))
                    return False
        self._write(self._current, text, enabled)
        return True

    def _on_set(self, event):
        if self._commit_field():
            self._refresh(self._current)

    def _on_clear(self, event):
        self._shortcut.ChangeValue("")
        self._on_set(event)

    def _toggle(self, event):
        if self._commit_field():
            self._refresh(self._current)
        else:
            self._enabled.SetValue(self._read(self._current)[1])

    def _reset(self, event):
        if wx.MessageBox(_("Restore the default shortcuts?"), _("Keyboard Shortcuts"),
                         wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION, self) == wx.YES:
            self._draft = self._config.defaults()
            self._refresh(self._current)

    def _apply(self, event):
        if not self._commit_field():
            return False
        try:
            self._config.commit(self._draft)
        except OSError as error:
            self._error(_("Shortcuts could not be saved: {error}").format(error=error))
            return False
        self._on_apply()
        self._refresh(self._current)
        return True

    def _ok(self, event):
        if self._apply(event):
            self.EndModal(wx.ID_OK)
