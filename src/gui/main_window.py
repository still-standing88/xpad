import os
import subprocess
from pathlib import Path
import wx
from app_info import APP_NAME
from core.config.settings import Settings
from core.text_tools import count_words, transform_lines
from core.constance.key_dict import DEFAULT_KEY_DICT
from core.models.document import Document
from core.models.session import Session
from core.session import SessionHandler, Cache, Recovery
from core.util.functions import read_file_with_encoding, write_file_atomic, detect_encoding, insert_time_date
from core.constance.syntax_templates import MARKDOWN_EXTENSIONS
from gui.shell.menu_bar import MenuBar, ID_NEW, ID_OPEN, ID_SAVE, ID_SAVE_AS, ID_SAVE_ALL, ID_CLOSE, ID_CLOSE_ALL, ID_REOPEN, ID_HIDE, ID_EXIT, ID_UNDO, ID_REDO, ID_CUT, ID_COPY, ID_PASTE, ID_SELECT_ALL, ID_GO_TO, ID_FIND, ID_FIND_NEXT, ID_FIND_PREV, ID_FIND_REPLACE, ID_INSERT_DATETIME, ID_ZOOM_IN, ID_ZOOM_OUT, ID_ZOOM_DEFAULT, ID_TOGGLE_WORDWRAP, ID_TOGGLE_STATUSBAR, ID_TOGGLE_PREVIEW, ID_TOGGLE_MINIMAL, ID_NAV_PREVIEW, ID_NAV_PREVIEW_PREV, ID_SETTINGS, ID_HOTKEY_CONFIG, ID_PROFILES, ID_ABOUT, ID_RELOAD_SESSION
from gui.shell.menu_bar import ID_CHECK_UPDATES, ID_WORD_COUNT, TEXT_COMMAND_IDS
from gui.shell.shortcuts import event_shortcut, parse_shortcut
from gui.shell.status_bar import StatusBar
from gui.shell.tool_bar import ToolBar
from gui.widgets.tab_control import TabControl
from gui.panels.documentpanel import DocumentPanel
from gui.panels.webview_panel import WebViewPanel
from gui.dialogs.settings_dialog import SettingsDialog
from gui.dialogs.key_config_dialog import KeyConfigDialog
from gui.dialogs.about_dialog import AboutDialog
from gui.dialogs.syntax_template_dialog import SyntaxTemplateDialog
from gui.dialogs.find_dialog import FindDialog
from gui.dialogs.goto_dialog import GoToDialog
from gui.dialogs.recovery_dialog import RecoveryDialog
from gui.dialogs.unsaved_changes_dialog import UnsavedChangesDialog, ID_YES_TO_ALL, ID_NO_TO_ALL
from gui.theme_switch import ThemeSwitch
from system_tray import SystemTrayIcon


class MainWindow(wx.Frame):
    def __init__(self):
        settings = Settings.get_instance()
        w = settings.get("window", "width", 1200)
        h = settings.get("window", "height", 800)
        x = settings.get("window", "x", -1)
        y = settings.get("window", "y", -1)
        super().__init__(None, title=APP_NAME, size=(w, h), pos=(x, y))
        if settings.get("window", "maximized", False):
            self.Maximize()

        self._settings = settings
        self._session_handler = SessionHandler.get_instance()
        self._status_bar = StatusBar.get_instance()
        self._theme = ThemeSwitch.get_instance()
        self._tray = None
        self._find_dialog = None
        self._updates = None
        self._native_edit_keys = {
            parse_shortcut(DEFAULT_KEY_DICT['edit'][action])
            for action in ('undo', 'redo', 'cut', 'copy', 'paste', 'select_all')
        }
        self._auto_save_timer = None
        self._snapshot_timer = None

        self._create_ui()
        self._bind_events()
        self._setup_timers()
        self._restore_session()
        self._check_recovery()
        self._apply_minimal_ui_state()
        self._update_view_menu_state()

    def _create_ui(self):
        self._menu_bar = MenuBar(self)
        self.SetMenuBar(self._menu_bar)
        self._menu_bar.bind_events(self._on_menu)

        toolbar = ToolBar(self)
        self.SetToolBar(toolbar)
        toolbar.Bind(wx.EVT_TOOL, self._on_tool)

        status_ctrl = self._status_bar.create(self)
        self.SetStatusBar(status_ctrl)

        self._main_splitter = wx.SplitterWindow(self, style=wx.SP_LIVE_UPDATE)

        self._tab_control = TabControl(
            self._main_splitter,
            close_confirm_callback=self._confirm_close_tab,
            on_closed_callback=self._on_tab_closed_by_notebook,
        )
        self._preview_panel = WebViewPanel(self._main_splitter)

        self._main_splitter.SplitVertically(self._tab_control, self._preview_panel)
        self._main_splitter.SetMinimumPaneSize(200)

        preview_ratio = self._settings.get("preview", "preview_width_ratio", 0.4)
        total_w = self.GetSize().GetWidth()
        self._main_splitter.SetSashPosition(int(total_w * (1 - preview_ratio)))

        self._update_preview_visibility()

    def _bind_events(self):
        self.Bind(wx.EVT_CLOSE, self._on_close)
        self.Bind(wx.EVT_CHAR_HOOK, self._on_shortcut)
        self.Bind(wx.EVT_SIZE, self._on_size)
        self.Bind(wx.EVT_ACTIVATE, self._on_activate)
        self._tab_control.Bind(wx.EVT_NOTEBOOK_PAGE_CHANGED, self._on_tab_changed)

    def _on_activate(self, event):
        if not event.GetActive():
            mode = self._settings.get("general", "auto_save_mode", "off")
            if mode == "focus":
                self._on_auto_save(None)
        event.Skip()

    def _setup_timers(self):
        mode = self._settings.get("general", "auto_save_mode", "off")
        if mode == "timed":
            interval = self._settings.get("general", "auto_save_interval", 30) * 1000
            self._auto_save_timer = wx.Timer(self)
            self.Bind(wx.EVT_TIMER, self._on_auto_save, self._auto_save_timer)
            self._auto_save_timer.Start(interval)

        snapshot_interval = self._settings.get("file", "draft_snapshot_interval", 60) * 1000
        self._snapshot_timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self._on_snapshot, self._snapshot_timer)
        self._snapshot_timer.Start(snapshot_interval)

    def _restore_session(self):
        if not self._settings.get("general", "restore_session", True):
            self._new_file()
            return
        session = self._session_handler.load_session()
        if not session.documents:
            self._new_file()
            return
        for doc in session.documents:
            if doc.file_path and os.path.exists(doc.file_path):
                self._open_file(doc.file_path, doc.encoding)
            elif doc.is_new:
                self._new_file()
        if session.active_index >= 0 and session.active_index < self._tab_control.get_tab_count():
            self._tab_control.set_current_index(session.active_index)

    def _check_recovery(self):
        recovery = Recovery.get_instance()
        if not recovery.has_recovery_data():
            return
        if self._settings.get("general", "silent_recovery", False):
            for doc in recovery.get_recoverable_docs():
                content = recovery.recover(doc["doc_path"])
                if content is not None:
                    self._open_recovered(doc["doc_path"], content)
            return
        dlg = RecoveryDialog(self)
        if dlg.ShowModal() == wx.ID_OK:
            for path, content in dlg.restored:
                self._open_recovered(path, content)
        dlg.Destroy()

    def _open_recovered(self, path, content):
        real_path = path if path and os.path.isfile(path) else ""
        if real_path:
            for i in range(self._tab_control.get_tab_count()):
                panel = self._tab_control.get_tab_panel(i)
                if isinstance(panel, DocumentPanel) and panel.get_document().file_path == real_path:
                    self._tab_control.set_current_index(i)
                    panel.set_text(content)
                    if panel.get_editor():
                        panel.get_editor().set_modified(True)
                    self._update_title()
                    return
        doc = Document(file_path=real_path, is_new=not real_path, editor_type=self._settings.get("general", "default_editor", "basic"))
        panel = DocumentPanel(self._tab_control, doc)
        panel.set_text(content)
        if panel.get_editor():
            panel.get_editor().set_modified(True)
        name = os.path.basename(real_path) if real_path else _("Untitled")
        self._tab_control.add_tab(panel, name)
        self._update_title()
        self._update_status_bar()

    def _get_current_editor(self):
        idx = self._tab_control.get_current_index()
        if idx < 0:
            return None
        panel = self._tab_control.get_tab_panel(idx)
        if panel and isinstance(panel, DocumentPanel):
            return panel.get_editor()
        return None

    def _get_current_doc_panel(self):
        idx = self._tab_control.get_current_index()
        if idx < 0:
            return None
        panel = self._tab_control.get_tab_panel(idx)
        if panel and isinstance(panel, DocumentPanel):
            return panel
        return None

    def _update_title(self):
        panel = self._get_current_doc_panel()
        if panel:
            doc = panel.get_document()
            title = doc.display_name
            if panel.is_modified():
                title = "*" + title
            self.SetTitle(f"{title} - {APP_NAME}")
        else:
            self.SetTitle(APP_NAME)

    def _update_status_bar(self):
        editor = self._get_current_editor()
        panel = self._get_current_doc_panel()
        if editor and panel:
            doc = panel.get_document()
            line = editor.get_current_line() + 1
            col = editor.get_current_column() + 1
            self._status_bar.update_line_col(line, col)
            self._status_bar.update_encoding(doc.encoding or "utf-8")
            self._status_bar.update_file_info(doc.display_name)
            sel = editor.get_selected_text()
            if sel:
                chars = len(sel)
                lines = sel.count("\n") + 1
                self._status_bar.update_selection(_("Sel: {chars} chars, {lines} lines").format(chars=chars, lines=lines))
            else:
                self._status_bar.update_selection("")
            total_lines = editor.get_line_count()
            self._status_bar.update_status(_("Lines: {count}").format(count=total_lines))

    def _update_preview(self):
        panel = self._get_current_doc_panel()
        if not panel:
            return
        auto = self._settings.get("preview", "auto_preview", True)
        if not auto:
            return
        doc = panel.get_document()
        if not doc:
            return
        ext = os.path.splitext(doc.file_path)[1].lower() if doc.file_path else ""
        is_md = ext in MARKDOWN_EXTENSIONS
        is_html = ext == ".html"
        if is_md or is_html:
            content = panel.get_text()
            self._preview_panel.render_preview(content, is_markdown=is_md, is_html=is_html)
        else:
            self._preview_panel.clear()

    def _update_preview_visibility(self):
        auto = self._settings.get("preview", "auto_preview", True)
        if auto:
            self._preview_panel.Show()
        else:
            self._preview_panel.Hide()
        self._main_splitter.UpdateSize()

    def _current_doc_is_markdown(self):
        panel = self._get_current_doc_panel()
        if not panel:
            return False
        doc = panel.get_document()
        if not doc or not doc.file_path:
            return False
        ext = os.path.splitext(doc.file_path)[1].lower()
        return ext in MARKDOWN_EXTENSIONS

    def _update_view_menu_state(self):
        menubar = self.GetMenuBar()
        if not menubar:
            return
        is_md = self._current_doc_is_markdown()
        auto_preview = self._settings.get("preview", "auto_preview", True)
        menubar.Enable(ID_TOGGLE_PREVIEW, is_md)
        menubar.Check(ID_TOGGLE_PREVIEW, bool(is_md and auto_preview))
        menubar.Enable(ID_NAV_PREVIEW, is_md and auto_preview)
        menubar.Enable(ID_NAV_PREVIEW_PREV, is_md and auto_preview)
        menubar.Check(ID_TOGGLE_MINIMAL, self._settings.get("general", "minimal_ui", False))

    def _get_navigable_panels(self):
        """Ordered list of focusable panel controls that are actually visible right now."""
        targets = []
        editor = self._get_current_editor()
        editor_ctrl = editor.get_control() if editor else None
        if editor_ctrl and editor_ctrl.IsShownOnScreen():
            targets.append(editor_ctrl)
        if self._current_doc_is_markdown():
            preview_ctrl = self._preview_panel.get_focus_target()
            if preview_ctrl and self._preview_panel.IsShown() and preview_ctrl.IsShownOnScreen():
                targets.append(preview_ctrl)
        return targets

    def _navigate_preview_focus(self, reverse=False):
        targets = self._get_navigable_panels()
        if len(targets) < 2:
            return
        focused = wx.Window.FindFocus()
        current_idx = -1
        for i, ctrl in enumerate(targets):
            if focused == ctrl or (focused and ctrl.IsDescendant(focused)):
                current_idx = i
                break
        step = -1 if reverse else 1
        next_idx = (current_idx + step) % len(targets)
        targets[next_idx].SetFocus()

    def _new_file(self):
        doc = Document(is_new=True, editor_type=self._settings.get("general", "default_editor", "basic"))
        panel = DocumentPanel(self._tab_control, doc)
        self._tab_control.add_tab(panel, _("Untitled"))
        self._update_title()
        self._update_status_bar()

    def _open_file(self, file_path=None, encoding=None):
        if file_path is None:
            wildcard = "|".join([
                f"{_('All files')} (*.*)|*.*",
                f"{_('Markdown')} (*.md)|*.md",
                f"{_('Text')} (*.txt)|*.txt",
            ])
            dlg = wx.FileDialog(self, _("Open File"), wildcard=wildcard, style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST)
            if dlg.ShowModal() == wx.ID_CANCEL:
                return
            file_path = dlg.GetPath()
            dlg.Destroy()

        for i in range(self._tab_control.get_tab_count()):
            panel = self._tab_control.get_tab_panel(i)
            if isinstance(panel, DocumentPanel):
                doc = panel.get_document()
                if doc.file_path == file_path:
                    self._tab_control.set_current_index(i)
                    return

        doc = Document(
            file_path=file_path,
            is_new=False,
            editor_type=self._settings.get("general", "default_editor", "basic"),
        )
        panel = DocumentPanel(self._tab_control, doc)
        panel.load_file(file_path, encoding)
        name = os.path.basename(file_path)
        self._tab_control.add_tab(panel, name)
        self._update_title()
        self._update_status_bar()
        self._update_preview()
        self._update_view_menu_state()

    def _save_file(self, save_as=False):
        panel = self._get_current_doc_panel()
        if not panel:
            return
        doc = panel.get_document()
        file_path = doc.file_path if not save_as else None

        if not file_path or doc.is_new or save_as:
            wildcard = f"{_('All files')} (*.*)|*.*"
            default = doc.file_path or "untitled.txt"
            dlg = wx.FileDialog(self, _("Save File"), defaultFile=default, wildcard=wildcard, style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT)
            if dlg.ShowModal() == wx.ID_CANCEL:
                return
            file_path = dlg.GetPath()
            dlg.Destroy()

        if panel.save_file(file_path):
            name = os.path.basename(file_path)
            idx = self._tab_control.get_current_index()
            self._tab_control.set_tab_title(idx, name)
            self._update_title()
            self._update_preview()
            self._update_view_menu_state()

    def _confirm_close_tab(self, index):
        panel = self._tab_control.get_tab_panel(index)
        if isinstance(panel, DocumentPanel) and panel.is_modified():
            self._tab_control.set_current_index(index)
            dlg = UnsavedChangesDialog(self, panel.get_document().display_name, show_to_all=False)
            result = dlg.ShowModal()
            dlg.Destroy()
            if result == wx.ID_CANCEL:
                return False
            elif result == wx.ID_YES:
                self._save_file()
                if panel.is_modified():
                    return False
        return True

    def _confirm_close_tabs_batch(self, indices):
        modified_indices = [
            i for i in indices
            if isinstance(self._tab_control.get_tab_panel(i), DocumentPanel)
            and self._tab_control.get_tab_panel(i).is_modified()
        ]
        show_to_all = len(modified_indices) > 1
        yes_to_all = False
        no_to_all = False
        for i in indices:
            panel = self._tab_control.get_tab_panel(i)
            if not (isinstance(panel, DocumentPanel) and panel.is_modified()):
                continue
            if yes_to_all:
                self._tab_control.set_current_index(i)
                self._save_file()
                if panel.is_modified():
                    return False
                continue
            if no_to_all:
                continue
            self._tab_control.set_current_index(i)
            dlg = UnsavedChangesDialog(self, panel.get_document().display_name, show_to_all=show_to_all)
            result = dlg.ShowModal()
            dlg.Destroy()
            if result == wx.ID_CANCEL:
                return False
            elif result == wx.ID_YES:
                self._save_file()
                if panel.is_modified():
                    return False
            elif result == ID_YES_TO_ALL:
                yes_to_all = True
                self._save_file()
                if panel.is_modified():
                    return False
            elif result == ID_NO_TO_ALL:
                no_to_all = True
        return True

    def _on_tab_closed_by_notebook(self, index):
        panel = self._tab_control.get_tab_panel(index)
        if isinstance(panel, DocumentPanel):
            doc = panel.get_document()
            if doc.file_path:
                self._session_handler.add_closed_tab(doc.file_path)
        wx.CallAfter(self._after_tab_closed)

    def _after_tab_closed(self):
        if self._tab_control.get_tab_count() == 0:
            self._new_file()
        self._update_title()
        self._update_status_bar()

    def _close_file(self):
        idx = self._tab_control.get_current_index()
        if idx < 0:
            return
        if not self._confirm_close_tab(idx):
            return
        panel = self._get_current_doc_panel()
        if panel:
            doc = panel.get_document()
            if doc.file_path:
                self._session_handler.add_closed_tab(doc.file_path)
        self._tab_control.remove_tab(idx)
        if self._tab_control.get_tab_count() == 0:
            self._new_file()
        self._update_title()
        self._update_status_bar()

    def _close_all(self):
        count = self._tab_control.get_tab_count()
        if count == 0:
            self._new_file()
            return
        if not self._confirm_close_tabs_batch(list(range(count))):
            return
        while self._tab_control.get_tab_count() > 0:
            self._tab_control.remove_tab(0)
        self._new_file()

    def _save_all(self):
        for i in range(self._tab_control.get_tab_count()):
            panel = self._tab_control.get_tab_panel(i)
            if isinstance(panel, DocumentPanel) and panel.is_modified():
                doc = panel.get_document()
                if doc.file_path and not doc.is_new:
                    panel.save_file()
                    self._tab_control.set_tab_title(i, os.path.basename(doc.file_path))
        self._update_title()
        self._update_preview()
        self._update_view_menu_state()

    def _reopen_closed_tab(self):
        path = self._session_handler.pop_closed_tab()
        if path and os.path.exists(path):
            self._open_file(path)

    def _toggle_minimal_ui(self):
        minimal = not self._settings.get("general", "minimal_ui", False)
        self._settings.set("general", "minimal_ui", minimal)
        self._settings.save()
        self._apply_minimal_ui_state()

    def _apply_minimal_ui_state(self):
        minimal = self._settings.get("general", "minimal_ui", False)
        tb = self.GetToolBar()
        if minimal:
            if tb:
                tb.Hide()
            self._status_bar.hide()
        else:
            if tb:
                tb.Show()
            if self._settings.get("general", "show_statusbar", True):
                self._status_bar.show()
        self._update_view_menu_state()
        self.Layout()
        self.SendSizeEvent()

    def _reload_session(self):
        self._close_all()
        session = self._session_handler.load_session()
        for doc in session.documents:
            if doc.file_path and os.path.exists(doc.file_path):
                self._open_file(doc.file_path, doc.encoding)
        if session.active_index >= 0:
            self._tab_control.set_current_index(session.active_index)

    def _on_shortcut(self, event):
        if not self.handle_shortcut(event):
            event.Skip()

    def handle_shortcut(self, event):
        focus = wx.Window.FindFocus()
        if not focus or wx.GetTopLevelParent(focus) is not self:
            return False
        shortcut = event_shortcut(event)
        command = self._menu_bar.bindings.get(shortcut)
        editor = self._get_current_editor()
        editor_focused = editor and focus is editor.get_control()
        if command is not None:
            item = self._menu_bar.FindItemById(command)
            if item.IsEnabled() and (command not in TEXT_COMMAND_IDS or editor_focused):
                self._on_menu(wx.CommandEvent(wx.EVT_MENU.typeId, command))
                return True
        # Keep a reassigned native editing chord from invoking its former command.
        return bool(editor_focused and shortcut in self._native_edit_keys)

    def _show_word_count(self, editor):
        text = editor.get_selected_text()
        scope = _("Selection") if text else _("Document")
        if not text:
            text = editor.get_text()
        message = _("{scope}\nWords: {words:,}\nCharacters: {characters:,}").format(
            scope=scope, words=count_words(text), characters=len(text))
        wx.MessageBox(message, _("Word Count"), wx.OK | wx.ICON_INFORMATION, self)

    def _transform_text(self, editor, action):
        if editor.is_readonly():
            return
        if action not in {"trim_trailing_whitespace", "sort_lines", "remove_duplicate_lines"}:
            getattr(editor, action)()
            return
        text = editor.get_selected_text()
        use_document = not text
        if use_document:
            text = editor.get_text()
        result = transform_lines(text, action)
        if result != text:
            if use_document:
                editor.select_all()
            editor.replace_selection(result)

    def _on_menu(self, event):
        eid = event.GetId()
        editor = self._get_current_editor()

        if eid == ID_NEW:
            self._new_file()
        elif eid == ID_OPEN:
            self._open_file()
        elif eid == ID_SAVE:
            self._save_file()
        elif eid == ID_SAVE_AS:
            self._save_file(save_as=True)
        elif eid == ID_SAVE_ALL:
            self._save_all()
        elif eid == ID_CLOSE:
            self._close_file()
        elif eid == ID_CLOSE_ALL:
            self._close_all()
        elif eid == ID_REOPEN:
            self._reopen_closed_tab()
        elif eid == ID_HIDE:
            self._hide_to_tray()
        elif eid == ID_EXIT:
            self.Close()
        elif eid == ID_UNDO and editor:
            editor.undo()
        elif eid == ID_REDO and editor:
            editor.redo()
        elif eid == ID_CUT and editor:
            editor.cut()
        elif eid == ID_COPY and editor:
            editor.copy()
        elif eid == ID_PASTE and editor:
            editor.paste()
        elif eid == ID_SELECT_ALL and editor:
            editor.select_all()
        elif eid == ID_GO_TO:
            self._show_goto()
        elif eid == ID_FIND:
            self._show_find(replace=False)
        elif eid == ID_FIND_NEXT and editor:
            editor.find_next()
        elif eid == ID_FIND_PREV and editor:
            editor.find_previous()
        elif eid == ID_FIND_REPLACE:
            self._show_find(replace=True)
        elif eid == ID_INSERT_DATETIME and editor:
            fmt = self._settings.get("general", "date_time_format", "%Y-%m-%d %H:%M:%S")
            editor.insert_text_at_cursor(insert_time_date(fmt))
        elif eid == ID_WORD_COUNT and editor:
            self._show_word_count(editor)
        elif eid in TEXT_COMMAND_IDS and editor:
            self._transform_text(editor, TEXT_COMMAND_IDS[eid])
        elif eid == ID_ZOOM_IN and editor:
            editor.zoom_in()
        elif eid == ID_ZOOM_OUT and editor:
            editor.zoom_out()
        elif eid == ID_ZOOM_DEFAULT and editor:
            editor.zoom_default()
        elif eid == ID_TOGGLE_WORDWRAP and editor:
            current = editor.get_word_wrap()
            editor.set_word_wrap(not current)
            self._settings.set("editor", "word_wrap", not current)
            self._settings.save()
        elif eid == ID_TOGGLE_STATUSBAR:
            if self._status_bar.is_visible():
                self._status_bar.hide()
                self._settings.set("general", "show_statusbar", False)
            else:
                self._status_bar.show()
                self._settings.set("general", "show_statusbar", True)
            self._settings.save()
        elif eid == ID_TOGGLE_PREVIEW:
            current = self._settings.get("preview", "auto_preview", True)
            self._settings.set("preview", "auto_preview", not current)
            self._settings.save()
            self._update_preview_visibility()
            self._update_preview()
            self._update_view_menu_state()
        elif eid == ID_TOGGLE_MINIMAL:
            self._toggle_minimal_ui()
        elif eid == ID_NAV_PREVIEW:
            self._navigate_preview_focus()
        elif eid == ID_NAV_PREVIEW_PREV:
            self._navigate_preview_focus(reverse=True)
        elif eid == ID_SETTINGS:
            self._show_settings()
        elif eid == ID_HOTKEY_CONFIG:
            self._show_key_config()
        elif eid == ID_PROFILES:
            dlg = SyntaxTemplateDialog(self)
            dlg.ShowModal()
            dlg.Destroy()
        elif eid == ID_CHECK_UPDATES:
            self.check_for_updates()
        elif eid == ID_ABOUT:
            dlg = AboutDialog(self)
            dlg.ShowModal()
            dlg.Destroy()
        elif eid == ID_RELOAD_SESSION:
            self._reload_session()

        self._update_status_bar()

    def _on_tool(self, event):
        eid = event.GetId()
        if eid == wx.ID_NEW:
            self._new_file()
        elif eid == wx.ID_OPEN:
            self._open_file()
        elif eid == wx.ID_SAVE:
            self._save_file()
        elif eid == wx.ID_UNDO:
            editor = self._get_current_editor()
            if editor:
                editor.undo()
        elif eid == wx.ID_REDO:
            editor = self._get_current_editor()
            if editor:
                editor.redo()
        elif eid == wx.ID_CUT:
            editor = self._get_current_editor()
            if editor:
                editor.cut()
        elif eid == wx.ID_COPY:
            editor = self._get_current_editor()
            if editor:
                editor.copy()
        elif eid == wx.ID_PASTE:
            editor = self._get_current_editor()
            if editor:
                editor.paste()
        elif eid == wx.ID_FIND:
            self._show_find(replace=False)
        self._update_status_bar()

    def _on_tab_changed(self, event):
        self._update_title()
        self._update_status_bar()
        self._update_preview()
        self._update_view_menu_state()
        panel = self._get_current_doc_panel()
        if panel:
            wx.CallAfter(panel.check_external_changes)
        event.Skip()

    def _on_close(self, event):
        hide = self._settings.get("general", "hide_to_tray_on_close", False)
        if hide and not event.CanVeto():
            self._save_session_data()
            self.Destroy()
            return

        if hide and event.CanVeto():
            self._save_session_data()
            self.Hide()
            if not self._tray:
                self._tray = SystemTrayIcon(self)
            return

        count = self._tab_control.get_tab_count()
        if not self._confirm_close_tabs_batch(list(range(count))):
            if event.CanVeto():
                event.Veto()
            return

        self._save_session_data()
        self.Destroy()

    def check_for_updates(self, automatic=False):
        if self._updates is None:
            from gui.dialogs.update_dialog import UpdateController

            self._updates = UpdateController(self)
        self._updates.check(automatic)

    def install_update(self, installer):
        indices = range(self._tab_control.get_tab_count())
        if not self._confirm_close_tabs_batch(list(indices)):
            return False
        self._save_session_data()
        msiexec = Path(os.environ["SystemRoot"]) / "System32" / "msiexec.exe"
        subprocess.Popen([str(msiexec), "/i", str(installer)])
        if self._tray:
            self._tray.Destroy()
            self._tray = None
        self.Destroy()
        return True

    def _save_session_data(self):
        docs = []
        for i in range(self._tab_control.get_tab_count()):
            panel = self._tab_control.get_tab_panel(i)
            if isinstance(panel, DocumentPanel):
                doc = panel.get_document()
                editor = panel.get_editor()
                if editor:
                    doc.cursor_pos = editor.get_cursor_pos()
                    doc.scroll_pos = editor.get_scroll_pos()
                docs.append(doc)

        session = Session(
            documents=docs,
            active_index=self._tab_control.get_current_index(),
            window_size=tuple(self.GetSize()),
            window_pos=tuple(self.GetPosition()),
            maximized=self.IsMaximized(),
        )
        self._session_handler.save_session(session)

        self._settings.set("window", "width", self.GetSize().GetWidth())
        self._settings.set("window", "height", self.GetSize().GetHeight())
        self._settings.set("window", "x", self.GetPosition().x)
        self._settings.set("window", "y", self.GetPosition().y)
        self._settings.set("window", "maximized", self.IsMaximized())
        self._settings.save()

    def _on_size(self, event):
        event.Skip()

    def _on_auto_save(self, event):
        for i in range(self._tab_control.get_tab_count()):
            panel = self._tab_control.get_tab_panel(i)
            if isinstance(panel, DocumentPanel) and panel.is_modified():
                doc = panel.get_document()
                if doc.file_path and not doc.is_new:
                    panel.save_file()

    def _on_snapshot(self, event):
        cache = Cache.get_instance()
        for i in range(self._tab_control.get_tab_count()):
            panel = self._tab_control.get_tab_panel(i)
            if isinstance(panel, DocumentPanel):
                doc = panel.get_document()
                content = panel.get_text()
                path = doc.file_path or f"untitled_{i}"
                cache.save_snapshot(path, content)

    def _hide_to_tray(self):
        self.Hide()
        if not self._tray:
            self._tray = SystemTrayIcon(self)

    def _show_settings(self):
        dlg = SettingsDialog(self, on_change=self._refresh_after_settings_change)
        dlg.ShowModal()
        dlg.Destroy()

    def _refresh_after_settings_change(self):
        for i in range(self._tab_control.get_tab_count()):
            panel = self._tab_control.get_tab_panel(i)
            if isinstance(panel, DocumentPanel):
                panel.apply_settings()
        self._theme.apply_theme(self)
        self._update_preview_visibility()
        self._update_preview()
        self._apply_minimal_ui_state()

    def _show_key_config(self):
        with KeyConfigDialog(self, self._menu_bar.shortcut_actions,
                             self._menu_bar.refresh_shortcuts) as dialog:
            dialog.ShowModal()

    def _show_find(self, replace=False):
        editor = self._get_current_editor()
        if not editor:
            return
        if self._find_dialog:
            self._find_dialog.Close()
        self._find_dialog = FindDialog(self, editor, replace_mode=replace)
        self._find_dialog.Show()

    def _show_goto(self):
        editor = self._get_current_editor()
        if not editor:
            return
        dlg = GoToDialog(self, editor)
        dlg.ShowModal()
        dlg.Destroy()
        self._update_status_bar()
