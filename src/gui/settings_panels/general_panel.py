import wx
from core.config.settings import Settings
from core.util.functions import get_supported_encodings, normalize_encoding_name, detect_os_default_encoding

# Settings that are only read once during startup (or into a resource that
# isn't re-created while running) and therefore need an app restart before a
# change takes effect. See xpad-adaptation-report.md for the per-setting
# reasoning behind this list.
RESTART_REQUIRED_FIELDS = {
    "general": {
        "language",          # catalog is installed once at startup (XPadApp.OnInit)
        "auto_save_mode",    # the auto-save wx.Timer is only created once in MainWindow._setup_timers
        "auto_save_interval",  # same timer -- its interval is fixed at startup
        "restore_session",   # only consulted once, during MainWindow._restore_session at startup
        "silent_recovery",   # only consulted once, during MainWindow._check_recovery at startup
    },
}

SETTINGS_FIELD_META = {
    "general": [
        ("language", _("Language"), "choice", ["system", "en", "es", "fr", "ar"]),
        ("theme", _("Theme"), "choice", ["system", "light", "dark"]),
        ("auto_save_mode", _("Auto-save mode"), "choice", ["off", "timed", "focus", "keystroke"]),
        ("auto_save_interval", _("Auto-save interval (sec)"), "int", (5, 3600)),
        ("restore_session", _("Restore last session on startup"), "bool"),
        ("minimal_ui", _("Minimal UI (distraction-free)"), "bool"),
        ("show_statusbar", _("Show status bar"), "bool"),
        ("default_editor", _("Default editor type"), "choice", ["syntax", "basic"]),
        ("detect_file_type", _("Auto-detect file type for preview"), "bool"),
        ("date_time_format", _("Date/time format"), "str"),
        ("open_files_on_launch", _("Open previous files on launch"), "bool"),
        ("hide_to_tray_on_close", _("Hide to tray on close"), "bool"),
        ("silent_recovery", _("Automatically restore unsaved changes on launch (no prompt)"), "bool"),
        ("auto_check_for_updates", _("Check for updates on startup"), "bool"),
    ],
    "editor": [
        ("font_family", _("Font family"), "str"),
        ("font_size", _("Font size"), "int", (6, 72)),
        ("tab_width", _("Tab width"), "int", (1, 16)),
        ("use_tabs", _("Use tabs instead of spaces"), "bool"),
        ("auto_indent", _("Auto-indent on Enter"), "bool"),
        ("auto_close_brackets", _("Auto-close brackets"), "bool"),
        ("word_wrap", _("Word wrap"), "bool"),
        ("show_line_numbers", _("Show line numbers"), "bool"),
        ("highlight_current_line", _("Highlight current line"), "bool"),
        ("long_line_indicator", _("Long line indicator"), "bool"),
        ("long_line_column", _("Long line column"), "int", (40, 500)),
        ("show_whitespace", _("Show whitespace"), "bool"),
        ("show_indentation_guides", _("Show indentation guides"), "bool"),
        ("brace_highlighting", _("Brace highlighting"), "bool"),
        ("zoom_level", _("Zoom level"), "int", (-20, 20)),
    ],
    "syntax_editor": [
        ("autocomplete_enabled", _("Enable autocomplete"), "bool"),
        ("autocomplete_threshold", _("Autocomplete threshold (chars)"), "int", (1, 10)),
        ("call_tips_enabled", _("Enable call tips"), "bool"),
        ("fold_enabled", _("Enable code folding"), "bool"),
        ("fold_markers", _("Fold marker style"), "choice", ["box", "arrow", "circle"]),
    ],
    "file": [
        ("default_encoding", _("Default encoding"), "choice", get_supported_encodings()),
        ("detect_encoding", _("Auto-detect encoding"), "bool"),
        ("backup_enabled", _("Enable backups"), "bool"),
        ("backup_directory", _("Backup directory"), "str"),
        ("draft_snapshot_interval", _("Snapshot interval (sec)"), "int", (10, 3600)),
        ("lazy_load_threshold", _("Lazy load threshold (bytes)"), "int", (0, 1048576000)),
        ("detect_external_changes", _("Detect external file changes"), "bool"),
    ],
    "preview": [
        ("auto_preview", _("Auto show preview"), "bool"),
        ("preview_position", _("Preview position"), "choice", ["right", "bottom", "left", "top"]),
        ("preview_width_ratio", _("Preview width ratio"), "float", (0.1, 0.8)),
    ],
    "search": [
        ("case_sensitive", _("Default case-sensitive search"), "bool"),
        ("whole_word", _("Default whole word search"), "bool"),
        ("use_regex", _("Default regex search"), "bool"),
        ("wrap_around", _("Default wrap-around search"), "bool"),
    ],
    "window": [
        ("width", _("Default window width"), "int", (400, 10000)),
        ("height", _("Default window height"), "int", (300, 10000)),
        ("maximized", _("Start maximized"), "bool"),
    ],
}


class SettingsPanelBase(wx.Panel):
    def __init__(self, parent, category):
        super().__init__(parent)
        self._settings = Settings.get_instance()
        self._category = category
        self._widgets = {}
        self._build()

    def _build(self):
        fields = SETTINGS_FIELD_META.get(self._category, [])
        self._restart_fields = RESTART_REQUIRED_FIELDS.get(self._category, set())
        self._initial_values = {}
        if not fields:
            label = wx.StaticText(self, label=_("No settings for category: {category}").format(category=self._category))
            sizer = wx.BoxSizer(wx.VERTICAL)
            sizer.Add(label, 0, wx.ALL, 10)
            self.SetSizer(sizer)
            return

        grid = wx.FlexGridSizer(len(fields), 2, 8, 8)
        grid.AddGrowableCol(1, 1)

        restart_tooltip = _("This setting only takes effect after restarting XPad.")

        for field_key, field_label, field_type, *field_extra in fields:
            val = self._settings.get(self._category, field_key)
            self._initial_values[field_key] = val
            needs_restart = field_key in self._restart_fields
            display_label = _("{label} (requires restart)").format(label=field_label) if needs_restart else field_label

            if field_type == "bool":
                grid.Add(wx.StaticText(self, label=""), 0)
                ctrl = wx.CheckBox(self, label=display_label)
                current = bool(val)
                ctrl.SetValue(current)
                if needs_restart:
                    ctrl.SetToolTip(restart_tooltip)
                grid.Add(ctrl, 0, wx.ALIGN_CENTER_VERTICAL)
                self._widgets[field_key] = ("bool", ctrl)
                continue

            lbl = wx.StaticText(self, label=display_label + ":")
            if needs_restart:
                lbl.SetToolTip(restart_tooltip)
            grid.Add(lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.ALIGN_RIGHT)

            if field_type == "choice":
                choices = field_extra[0] if field_extra else []
                display_val = self._display_choice_value(field_key, val, choices)
                ctrl = wx.ComboBox(self, value=display_val, choices=choices, style=wx.CB_DROPDOWN | wx.CB_READONLY)
                ctrl.SetName(field_label)
                grid.Add(ctrl, 0, wx.EXPAND | wx.ALIGN_CENTER_VERTICAL)
                self._widgets[field_key] = ("choice", ctrl)

            elif field_type == "int":
                lo, hi = field_extra[0] if field_extra else (0, 99999)
                ctrl = wx.SpinCtrl(self, value=str(val), min=lo, max=hi)
                ctrl.SetName(field_label)
                grid.Add(ctrl, 0, wx.EXPAND | wx.ALIGN_CENTER_VERTICAL)
                self._widgets[field_key] = ("int", ctrl)

            elif field_type == "float":
                lo, hi = field_extra[0] if field_extra else (0.0, 1.0)
                ctrl = wx.SpinCtrlDouble(self, value=str(val), min=lo, max=hi, inc=0.05)
                ctrl.SetDigits(2)
                ctrl.SetName(field_label)
                grid.Add(ctrl, 0, wx.EXPAND | wx.ALIGN_CENTER_VERTICAL)
                self._widgets[field_key] = ("float", ctrl)

            elif field_type == "str":
                ctrl = wx.TextCtrl(self, value=str(val or ""))
                ctrl.SetName(field_label)
                grid.Add(ctrl, 0, wx.EXPAND | wx.ALIGN_CENTER_VERTICAL)
                self._widgets[field_key] = ("str", ctrl)

            if needs_restart:
                ctrl.SetToolTip(restart_tooltip)

        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(grid, 1, wx.EXPAND | wx.ALL, 12)
        self.SetSizer(outer)

    def _display_choice_value(self, field_key, val, choices):
        if field_key == "default_encoding":
            normalized = normalize_encoding_name(val) if val else None
            if normalized and normalized in choices:
                return normalized
            fallback = detect_os_default_encoding()
            return fallback if fallback in choices else (choices[0] if choices else "")
        return str(val or "")

    def _choices_for(self, field_key):
        for fk, fl, ft, *extra in SETTINGS_FIELD_META.get(self._category, []):
            if fk == field_key and ft == "choice":
                return extra[0] if extra else []
        return []

    def apply_changes(self):
        """Write widget values into Settings; return the restart-required field
        keys whose value actually changed, so callers can offer a restart."""
        changed_restart_fields = []
        for field_key, (field_type, ctrl) in self._widgets.items():
            if field_type == "bool":
                val = ctrl.IsChecked()
            elif field_type == "int":
                val = ctrl.GetValue()
            elif field_type == "float":
                val = ctrl.GetValue()
            elif field_type == "str" or field_type == "choice":
                val = ctrl.GetValue()
            else:
                continue
            if field_key in self._restart_fields and val != self._initial_values.get(field_key):
                changed_restart_fields.append(field_key)
            self._settings.set(self._category, field_key, val)
            self._initial_values[field_key] = val
        return changed_restart_fields

    def load_settings(self):
        for field_key, (field_type, ctrl) in self._widgets.items():
            val = self._settings.get(self._category, field_key)
            if field_type == "bool":
                ctrl.SetValue(bool(val))
            elif field_type == "int":
                ctrl.SetValue(val)
            elif field_type == "float":
                ctrl.SetValue(float(val))
            elif field_type == "choice":
                ctrl.SetValue(self._display_choice_value(field_key, val, self._choices_for(field_key)))
            elif field_type == "str":
                ctrl.SetValue(str(val or ""))
            self._initial_values[field_key] = val


class GeneralSettingsPanel(SettingsPanelBase):
    def __init__(self, parent, category="general"):
        super().__init__(parent, category)


class EditorFeaturesPanel(SettingsPanelBase):
    def __init__(self, parent, category="editor"):
        super().__init__(parent, category)


class SyntaxEditorPanel(SettingsPanelBase):
    def __init__(self, parent, category="syntax_editor"):
        super().__init__(parent, category)


class FileSettingsPanel(SettingsPanelBase):
    def __init__(self, parent, category="file"):
        super().__init__(parent, category)


class PreviewSettingsPanel(SettingsPanelBase):
    def __init__(self, parent, category="preview"):
        super().__init__(parent, category)


class SearchSettingsPanel(SettingsPanelBase):
    def __init__(self, parent, category="search"):
        super().__init__(parent, category)


class WindowSettingsPanel(SettingsPanelBase):
    def __init__(self, parent, category="window"):
        super().__init__(parent, category)
