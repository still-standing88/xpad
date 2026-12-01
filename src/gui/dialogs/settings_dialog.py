import wx
from core.config.settings import Settings
from core.util.functions import restart_app, set_restart_flag
from gui.settings_panels.general_panel import (
    GeneralSettingsPanel, EditorFeaturesPanel, SyntaxEditorPanel,
    FileSettingsPanel, PreviewSettingsPanel, SearchSettingsPanel, WindowSettingsPanel,
)


class SettingsDialog(wx.Dialog):
    def __init__(self, parent, on_change=None):
        super().__init__(parent, title=_("Settings"), size=(720, 580))
        self._settings = Settings.get_instance()
        self._on_change = on_change
        self._snapshot = {}
        self._panels = []
        self._create_ui()

    def _create_ui(self):
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        splitter = wx.SplitterWindow(self, style=wx.SP_LIVE_UPDATE)

        tree = wx.TreeCtrl(splitter, style=wx.TR_DEFAULT_STYLE | wx.TR_SINGLE | wx.TR_HAS_BUTTONS)
        tree.SetName(_("Settings categories"))
        panel_area = wx.Panel(splitter)
        panel_sizer = wx.BoxSizer(wx.VERTICAL)
        panel_area.SetSizer(panel_sizer)

        root = tree.AddRoot(_("Settings"))
        general_item = tree.AppendItem(root, _("General"))
        editor_item = tree.AppendItem(root, _("Editor"))
        syntax_item = tree.AppendItem(root, _("Syntax Editor"))
        file_item = tree.AppendItem(root, _("File"))
        preview_item = tree.AppendItem(root, _("Preview"))
        search_item = tree.AppendItem(root, _("Search"))
        window_item = tree.AppendItem(root, _("Window"))

        items = [
            (general_item, GeneralSettingsPanel),
            (editor_item, EditorFeaturesPanel),
            (syntax_item, SyntaxEditorPanel),
            (file_item, FileSettingsPanel),
            (preview_item, PreviewSettingsPanel),
            (search_item, SearchSettingsPanel),
            (window_item, WindowSettingsPanel),
        ]

        self._panel_map = {}

        for item, panel_class in items:
            panel = panel_class(panel_area)
            panel.Hide()
            panel_sizer.Add(panel, 1, wx.EXPAND)
            self._panel_map[item] = panel
            self._panels.append(panel)

        splitter.SplitVertically(tree, panel_area, 180)
        splitter.SetMinimumPaneSize(150)
        main_sizer.Add(splitter, 1, wx.EXPAND)

        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        apply_btn = wx.Button(self, wx.ID_APPLY, _("Apply"))
        ok_btn = wx.Button(self, wx.ID_OK, _("OK"))
        cancel_btn = wx.Button(self, wx.ID_CANCEL, _("Cancel"))
        reset_btn = wx.Button(self, wx.ID_RESET, _("Reset"))
        btn_sizer.Add(apply_btn, 0, wx.RIGHT, 5)
        btn_sizer.Add(ok_btn, 0, wx.RIGHT, 5)
        btn_sizer.Add(cancel_btn, 0, wx.RIGHT, 5)
        btn_sizer.Add(reset_btn)
        main_sizer.Add(btn_sizer, 0, wx.ALL | wx.ALIGN_RIGHT, 8)

        self.SetSizer(main_sizer)

        tree.Bind(wx.EVT_TREE_SEL_CHANGED, self._on_tree_sel_changed)
        self.Bind(wx.EVT_BUTTON, self._on_apply, apply_btn)
        self.Bind(wx.EVT_BUTTON, self._on_ok, ok_btn)
        self.Bind(wx.EVT_BUTTON, self._on_cancel, cancel_btn)
        self.Bind(wx.EVT_BUTTON, self._on_reset, reset_btn)

        self._take_snapshot()
        self._show_panel(general_item)

    def _take_snapshot(self):
        self._snapshot = self._settings.get_all()

    def _restore_snapshot(self):
        self._settings.set_all(self._snapshot)

    def _on_tree_sel_changed(self, event):
        item = event.GetItem()
        self._show_panel(item)

    def _show_panel(self, tree_item):
        for panel in self._panels:
            panel.Hide()
        if tree_item in self._panel_map:
            panel = self._panel_map[tree_item]
            panel.Show()
            panel.GetParent().Layout()

    def _apply_all_panels(self):
        restart_fields = []
        for panel in self._panels:
            restart_fields.extend(panel.apply_changes())
        return restart_fields

    def _on_apply(self, event):
        restart_fields = self._apply_all_panels()
        self._settings.save()
        if self._on_change:
            self._on_change()
        if restart_fields:
            self._prompt_restart()

    def _on_ok(self, event):
        restart_fields = self._apply_all_panels()
        self._settings.save()
        if self._on_change:
            self._on_change()
        if restart_fields:
            self._prompt_restart()
        self.EndModal(wx.ID_OK)

    def _on_cancel(self, event):
        self._restore_snapshot()
        self.EndModal(wx.ID_CANCEL)

    def _on_reset(self, event):
        dlg = wx.MessageDialog(self, _("Reset all settings to defaults?"), _("Confirm Reset"),
                               wx.YES_NO | wx.ICON_QUESTION)
        if dlg.ShowModal() == wx.ID_YES:
            self._settings.reset_to_defaults()
            for panel in self._panels:
                panel.load_settings()
        dlg.Destroy()

    def _prompt_restart(self):
        dlg = wx.MessageDialog(
            self,
            _("Some changed settings only take effect after restarting XPad "
              "(language, auto-save timing, session restore, and crash recovery).\n\n"
              "Restart now?"),
            _("Restart Required"),
            wx.YES_NO | wx.ICON_INFORMATION,
        )
        answer = dlg.ShowModal()
        dlg.Destroy()
        if answer == wx.ID_YES:
            set_restart_flag(True)
            restart_app()
