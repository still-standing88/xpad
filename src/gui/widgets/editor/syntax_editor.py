import wx
import wx.stc as stc
import re
from gui.widgets.editor.abstract_editor import AbstractEditor
from core.config.settings import Settings
from core.constance.syntax_templates import (
    SYNTAX_STYLES, THEME_DARK, THEME_LIGHT,
    MARKDOWN_LEXER, NULL_LEXER,
    MARKDOWN_EXTENSIONS, PLAINTEXT_EXTENSIONS,
    MARKDOWN_HEADER_KEYWORDS, MARKDOWN_KEYWORDS,
    EXTENSION_LEXER_MAP, LEXER_KEYWORD_MAP,
)


class SyntaxEditor(AbstractEditor):
    MARGIN_LINE_NUMBERS = 0
    MARGIN_SYMBOLS = 1

    def __init__(self, parent, doc):
        super().__init__(parent, doc)
        self._settings = Settings.get_instance()
        self._find_text = ""
        self._find_flags = 0
        self._last_find_start = -1
        self._last_find_end = -1
        self._theme_dark = False
        self._create_control()
        self._apply_all_settings()

    def _create_control(self):
        self._ctrl = stc.StyledTextCtrl(self._parent, style=wx.NO_FULL_REPAINT_ON_RESIZE)
        self._ctrl.SetName(_("Text editor"))
        self._ctrl.Bind(stc.EVT_STC_MODIFIED, self._on_modified)
        self._ctrl.Bind(stc.EVT_STC_CHARADDED, self._on_char_added)
        self._ctrl.Bind(stc.EVT_STC_UPDATEUI, self._on_update_ui)
        self._ctrl.Bind(wx.EVT_KEY_DOWN, self._on_key_down)

    def _on_modified(self, event):
        mod_type = event.GetModificationType()
        if mod_type & (stc.STC_MOD_INSERTTEXT | stc.STC_MOD_DELETETEXT):
            self._modified = True
            if self._settings.get("general", "auto_save_mode", "off") == "keystroke":
                wx.CallAfter(self._trigger_auto_save)
        event.Skip()

    def _on_char_added(self, event):
        ch = chr(event.GetCharacter())
        if self._settings.get("editor", "auto_close_brackets", True):
            pairs = {"(": ")", "[": "]", "{": "}", "'": "'", '"': '"', "<": ">"}
            if ch in pairs:
                pos = self._ctrl.GetCurrentPos()
                self._ctrl.InsertText(pos, pairs[ch])
                self._ctrl.SetSelection(pos, pos)

        if self._settings.get("syntax_editor", "autocomplete_enabled", True):
            threshold = self._settings.get("syntax_editor", "autocomplete_threshold", 3)
            pos = self._ctrl.GetCurrentPos()
            start = self._ctrl.WordStartPosition(pos, True)
            if pos - start >= threshold:
                if not self._ctrl.AutoCompActive():
                    keywords = self._get_all_keywords()
                    if keywords:
                        self._ctrl.AutoCompSetIgnoreCase(True)
                        self._ctrl.AutoCompSetAutoHide(True)
                        self._ctrl.AutoCompSetChooseSingle(False)
                        self._ctrl.AutoCompShow(pos - start, " ".join(sorted(list(set(keywords)))))
        event.Skip()

    def _get_all_keywords(self):
        kw = []
        lexer = self._ctrl.GetLexer()
        kw_map = LEXER_KEYWORD_MAP.get(lexer, {})
        for klist in kw_map.values():
            kw.extend(klist)
        for profile in self._get_matching_profiles():
            kw.extend(profile.keywords)
            kw.extend(profile.snippets.keys())
        text = self._ctrl.GetText()
        words = re.findall(r"\b\w{3,}\b", text)
        kw.extend(words)
        return list(set(kw))

    def _get_matching_profiles(self):
        ext = self._get_extension(self._doc.file_path) if self._doc and self._doc.file_path else ""
        if not ext:
            return []
        from core.config.profile_store import ProfileStore
        return ProfileStore.get_instance().profiles_for_extension(ext)

    def _try_expand_snippet(self):
        pos = self._ctrl.GetCurrentPos()
        start = self._ctrl.WordStartPosition(pos, True)
        trigger = self._ctrl.GetTextRange(start, pos)
        if not trigger:
            return False
        for profile in self._get_matching_profiles():
            expansion = profile.snippets.get(trigger)
            if expansion is not None:
                self._ctrl.SetTargetStart(start)
                self._ctrl.SetTargetEnd(pos)
                self._ctrl.ReplaceTarget(expansion)
                new_pos = start + len(expansion)
                self._ctrl.SetCurrentPos(new_pos)
                self._ctrl.SetSelection(new_pos, new_pos)
                return True
        return False

    def _trigger_auto_save(self):
        parent = self.GetParent()
        while parent and not hasattr(parent, "save_file"):
            parent = parent.GetParent()
        if parent and hasattr(parent, "save_file"):
            parent.save_file()

    def _on_update_ui(self, event):
        if self._settings.get("editor", "brace_highlighting", True):
            self._highlight_braces()
        event.Skip()

    def _on_key_down(self, event):
        if self.route_shortcut(event):
            return
        keycode = event.GetKeyCode()
        mods = event.GetModifiers()
        if keycode == wx.WXK_TAB and not event.HasAnyModifiers() and not self._ctrl.AutoCompActive():
            if self._try_expand_snippet():
                return
        if keycode == wx.WXK_RETURN and self._settings.get("editor", "auto_indent", True):
            pos = self._ctrl.GetCurrentPos()
            line = self._ctrl.LineFromPosition(pos)
            line_text = self._ctrl.GetLine(line)
            indent = ""
            for c in line_text:
                if c in (" ", "	"):
                    indent += c
                else:
                    break
            self._ctrl.NewLine()
            if indent:
                cur_pos = self._ctrl.GetCurrentPos()
                self._ctrl.InsertText(cur_pos, indent)
                self._ctrl.SetCurrentPos(cur_pos + len(indent))
                self._ctrl.SetSelection(cur_pos + len(indent), cur_pos + len(indent))
            return
        event.Skip()

    def _highlight_braces(self):
        pos = self._ctrl.GetCurrentPos()
        char_before = self._ctrl.GetCharAt(pos - 1)
        char_at = self._ctrl.GetCharAt(pos)
        brace_pos = -1
        for ch, code in [("(", 40), (")", 41), ("[", 91), ("]", 93), ("{", 123), ("}", 125)]:
            if char_before == code:
                brace_pos = self._ctrl.BraceMatch(pos - 1)
                if brace_pos != stc.STC_INVALID_POSITION:
                    self._ctrl.BraceHighlight(pos - 1, brace_pos)
                else:
                    self._ctrl.BraceBadLight(pos - 1)
                return
            if char_at == code:
                brace_pos = self._ctrl.BraceMatch(pos)
                if brace_pos != stc.STC_INVALID_POSITION:
                    self._ctrl.BraceHighlight(pos, brace_pos)
                else:
                    self._ctrl.BraceBadLight(pos)
                return
        self._ctrl.BraceHighlight(stc.STC_INVALID_POSITION, stc.STC_INVALID_POSITION)

    def _apply_all_settings(self):
        self._apply_theme()
        self._apply_font()
        self._apply_margins()
        self._apply_indentation()
        self._apply_line_settings()
        self._apply_whitespace()
        self._apply_folding()
        self._apply_lexer()
        self._apply_zoom()

    def _apply_theme(self):
        theme = self._settings.get("general", "theme", "system")
        if theme == "dark":
            self._theme_dark = True
        elif theme == "light":
            self._theme_dark = False
        else:
            try:
                dark = wx.SystemSettings.GetAppearance().IsDark()
                self._theme_dark = dark
            except Exception:
                self._theme_dark = False

        styles = THEME_DARK if self._theme_dark else THEME_LIGHT
        default_style = styles.get("default", SYNTAX_STYLES["default"])

        bg = default_style.get("back", "#FFFFFF")
        fg = default_style.get("fore", "#000000")
        self._ctrl.StyleSetBackground(stc.STC_STYLE_DEFAULT, bg)
        self._ctrl.StyleSetForeground(stc.STC_STYLE_DEFAULT, fg)

        self._ctrl.SetCaretForeground(fg)
        self._ctrl.SetSelBackground(True, self._color_from_style(styles.get("selection", {}), bg))

        for style_id in range(256):
            self._ctrl.StyleSetBackground(style_id, bg)
            self._ctrl.StyleSetForeground(style_id, fg)

        ln_style = styles.get("line_number", {})
        self._ctrl.StyleSetForeground(stc.STC_STYLE_LINENUMBER, ln_style.get("fore", "#808080"))
        self._ctrl.StyleSetBackground(stc.STC_STYLE_LINENUMBER, ln_style.get("back", "#F0F0F0"))

        brace_good = styles.get("brace_good", {})
        self._ctrl.StyleSetForeground(stc.STC_STYLE_BRACELIGHT, brace_good.get("fore", "#0000FF"))
        self._ctrl.StyleSetBold(stc.STC_STYLE_BRACELIGHT, True)

        brace_bad = styles.get("brace_bad", {})
        self._ctrl.StyleSetForeground(stc.STC_STYLE_BRACEBAD, brace_bad.get("fore", "#FF0000"))
        self._ctrl.StyleSetBold(stc.STC_STYLE_BRACEBAD, True)

        self._ctrl.StyleSetForeground(stc.STC_STYLE_INDENTGUIDE, styles.get("whitespace", {}).get("fore", "#C0C0C0"))

        self._apply_lexer_styles(styles)

    def _color_from_style(self, style_dict, default="#FFFFFF"):
        return style_dict.get("back", default) if isinstance(style_dict, dict) else default

    def _apply_lexer_styles(self, styles):
        kw_style = styles.get("keyword", {})
        kw2_style = styles.get("keyword2", {})
        str_style = styles.get("string", {})
        num_style = styles.get("number", {})
        cmt_style = styles.get("comment", {})

        md_styles = {
            0: styles.get("default", {}),
            1: styles.get("default", {}),
            2: styles.get("markdown_bold", kw_style),
            3: styles.get("markdown_bold", kw_style),
            4: styles.get("markdown_italic", {}),
            5: styles.get("markdown_italic", {}),
            6: styles.get("markdown_header", kw_style),
            7: styles.get("markdown_header", kw_style),
            8: styles.get("markdown_header", kw_style),
            9: styles.get("markdown_header", kw_style),
            10: styles.get("markdown_header", kw_style),
            11: styles.get("markdown_header", kw_style),
            12: styles.get("default", {}),
            13: styles.get("markdown_list", kw2_style),
            14: styles.get("markdown_list", kw2_style),
            15: styles.get("markdown_quote", cmt_style),
            16: styles.get("default", {}),
            17: kw_style,
            18: styles.get("markdown_link", {}),
            19: styles.get("markdown_code", str_style),
            20: styles.get("markdown_code", str_style),
            21: styles.get("markdown_code", str_style),
        }

        for sid, sdict in md_styles.items():
            if "fore" in sdict:
                self._ctrl.StyleSetForeground(sid, sdict["fore"])
            if "back" in sdict:
                self._ctrl.StyleSetBackground(sid, sdict["back"])
            if sdict.get("bold"):
                self._ctrl.StyleSetBold(sid, True)
            if sdict.get("italic"):
                self._ctrl.StyleSetItalic(sid, True)

        for key_id in ["default", "keyword", "keyword2", "string", "number", "comment"]:
            pass

    def _apply_font(self):
        font_family = self._settings.get("editor", "font_family", "Consolas")
        font_size = self._settings.get("editor", "font_size", 10)
        zoom = self._settings.get("editor", "zoom_level", 0)
        self._ctrl.StyleSetFaceName(stc.STC_STYLE_DEFAULT, font_family)
        self._ctrl.StyleSetSize(stc.STC_STYLE_DEFAULT, font_size + zoom)
        self._ctrl.StyleClearAll()

    def _apply_margins(self):
        show_ln = self._settings.get("editor", "show_line_numbers", True)
        if show_ln:
            self._ctrl.SetMarginType(self.MARGIN_LINE_NUMBERS, stc.STC_MARGIN_NUMBER)
            self._ctrl.SetMarginWidth(self.MARGIN_LINE_NUMBERS, 50)
        else:
            self._ctrl.SetMarginWidth(self.MARGIN_LINE_NUMBERS, 0)

        self._ctrl.SetMarginType(self.MARGIN_SYMBOLS, stc.STC_MARGIN_SYMBOL)
        self._ctrl.SetMarginWidth(self.MARGIN_SYMBOLS, 16)
        self._ctrl.SetMarginMask(self.MARGIN_SYMBOLS, stc.STC_MASK_FOLDERS)
        self._ctrl.SetMarginSensitive(self.MARGIN_SYMBOLS, True)

    def _apply_indentation(self):
        tab_width = self._settings.get("editor", "tab_width", 4)
        use_tabs = self._settings.get("editor", "use_tabs", False)
        self._ctrl.SetTabWidth(tab_width)
        self._ctrl.SetIndent(tab_width)
        self._ctrl.SetUseTabs(use_tabs)
        self._ctrl.SetTabIndents(True)
        self._ctrl.SetBackSpaceUnIndents(True)

        show_guides = self._settings.get("editor", "show_indentation_guides", True)
        self._ctrl.SetIndentationGuides(show_guides)

    def _apply_line_settings(self):
        highlight = self._settings.get("editor", "highlight_current_line", True)
        self._ctrl.SetCaretLineVisible(highlight)
        styles = THEME_DARK if self._theme_dark else THEME_LIGHT
        cl_style = styles.get("current_line", {})
        if "back" in cl_style:
            self._ctrl.SetCaretLineBackground(cl_style["back"])

        long_line = self._settings.get("editor", "long_line_indicator", True)
        long_col = self._settings.get("editor", "long_line_column", 80)
        if long_line:
            self._ctrl.SetEdgeMode(stc.STC_EDGE_LINE)
            self._ctrl.SetEdgeColumn(long_col)
            ll_style = styles.get("long_line", {})
            self._ctrl.SetEdgeColour(ll_style.get("back", "#FFF0F0"))
        else:
            self._ctrl.SetEdgeMode(stc.STC_EDGE_NONE)

    def _apply_whitespace(self):
        show_ws = self._settings.get("editor", "show_whitespace", False)
        if show_ws:
            self._ctrl.SetViewWhiteSpace(stc.STC_WS_VISIBLEALWAYS)
        else:
            self._ctrl.SetViewWhiteSpace(stc.STC_WS_INVISIBLE)

    def _apply_folding(self):
        fold_enabled = self._settings.get("syntax_editor", "fold_enabled", True)
        if fold_enabled:
            self._ctrl.SetProperty("fold", "1")
            self._ctrl.SetProperty("fold.comment", "1")
            self._ctrl.SetProperty("fold.compact", "0")
            self._ctrl.SetProperty("fold.preprocessor", "1")

            self._ctrl.MarkerDefine(stc.STC_MARKNUM_FOLDER, stc.STC_MARK_BOXPLUS)
            self._ctrl.MarkerDefine(stc.STC_MARKNUM_FOLDEROPEN, stc.STC_MARK_BOXMINUS)
            self._ctrl.MarkerDefine(stc.STC_MARKNUM_FOLDEREND, stc.STC_MARK_BOXPLUSCONNECTED)
            self._ctrl.MarkerDefine(stc.STC_MARKNUM_FOLDERMIDTAIL, stc.STC_MARK_TCORNER)
            self._ctrl.MarkerDefine(stc.STC_MARKNUM_FOLDEROPENMID, stc.STC_MARK_BOXMINUSCONNECTED)
            self._ctrl.MarkerDefine(stc.STC_MARKNUM_FOLDERSUB, stc.STC_MARK_VLINE)
            self._ctrl.MarkerDefine(stc.STC_MARKNUM_FOLDERTAIL, stc.STC_MARK_LCORNER)

            fg = wx.Colour(128, 128, 128)
            bg = wx.Colour(240, 240, 240)
            for mid in [stc.STC_MARKNUM_FOLDER, stc.STC_MARKNUM_FOLDEROPEN,
                        stc.STC_MARKNUM_FOLDEREND, stc.STC_MARKNUM_FOLDERMIDTAIL,
                        stc.STC_MARKNUM_FOLDEROPENMID, stc.STC_MARKNUM_FOLDERSUB,
                        stc.STC_MARKNUM_FOLDERTAIL]:
                self._ctrl.MarkerSetForeground(mid, fg)
                self._ctrl.MarkerSetBackground(mid, bg)

            self._ctrl.SetFoldFlags(stc.STC_FOLDFLAG_LINEAFTER_CONTRACTED)
        else:
            self._ctrl.SetProperty("fold", "0")

    def _apply_lexer(self):
        doc = self._doc
        file_path = doc.file_path if doc else ""
        lexer_id = NULL_LEXER
        if file_path:
            ext = self._get_extension(file_path)
            lexer_id = EXTENSION_LEXER_MAP.get(ext, NULL_LEXER)
        self._ctrl.SetLexer(lexer_id)
        kw_map = LEXER_KEYWORD_MAP.get(lexer_id, {})
        for idx, words in kw_map.items():
            self._ctrl.SetKeyWords(idx, " ".join(words))
        self._ctrl.Colourise(0, -1)

    def _get_extension(self, path):
        import os
        _, ext = os.path.splitext(path)
        return ext.lower()

    def _apply_zoom(self):
        zoom = self._settings.get("editor", "zoom_level", 0)
        self._ctrl.SetZoom(zoom)

    def _update_lexer_for_file(self, file_path):
        lexer_id = NULL_LEXER
        if file_path:
            ext = self._get_extension(file_path)
            lexer_id = EXTENSION_LEXER_MAP.get(ext, NULL_LEXER)
        self._ctrl.SetLexer(lexer_id)
        kw_map = LEXER_KEYWORD_MAP.get(lexer_id, {})
        for idx, words in kw_map.items():
            self._ctrl.SetKeyWords(idx, " ".join(words))
        self._ctrl.Colourise(0, -1)

    def get_control(self):
        return self._ctrl

    def get_text(self):
        return self._ctrl.GetText()

    def set_text(self, text):
        self._ctrl.SetText(text)
        self._ctrl.EmptyUndoBuffer()
        self._ctrl.SetSavePoint()
        self._modified = False

    def get_selected_text(self):
        return self._ctrl.GetSelectedText()

    def replace_selection(self, text):
        self._ctrl.ReplaceSelection(text)

    def get_selection_start(self):
        return self._ctrl.GetSelectionStart()

    def get_selection_end(self):
        return self._ctrl.GetSelectionEnd()

    def set_selection(self, start, end):
        self._ctrl.SetSelection(start, end)

    def get_cursor_pos(self):
        return self._ctrl.GetCurrentPos()

    def set_cursor_pos(self, pos):
        self._ctrl.SetCurrentPos(pos)
        self._ctrl.SetSelection(pos, pos)

    def get_line_count(self):
        return self._ctrl.GetLineCount()

    def get_current_line(self):
        return self._ctrl.LineFromPosition(self._ctrl.GetCurrentPos())

    def get_current_column(self):
        pos = self._ctrl.GetCurrentPos()
        line = self._ctrl.LineFromPosition(pos)
        line_start = self._ctrl.PositionFromLine(line)
        return pos - line_start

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
        self._ctrl.ZoomIn()

    def zoom_out(self):
        self._ctrl.ZoomOut()

    def zoom_default(self):
        self._ctrl.SetZoom(0)
        self._settings.set("editor", "zoom_level", 0)

    def set_word_wrap(self, wrap):
        if wrap:
            self._ctrl.SetWrapMode(stc.STC_WRAP_WORD)
        else:
            self._ctrl.SetWrapMode(stc.STC_WRAP_NONE)

    def get_word_wrap(self):
        return self._ctrl.GetWrapMode() != stc.STC_WRAP_NONE

    def set_readonly(self, readonly):
        self._ctrl.SetReadOnly(readonly)

    def is_readonly(self):
        return self._ctrl.GetReadOnly()

    def set_modified(self, modified):
        self._modified = modified
        if not modified:
            self._ctrl.SetSavePoint()

    def is_modified(self):
        return self._modified or self._ctrl.GetModify()

    def go_to_line(self, line):
        if line < 1:
            line = 1
        self._ctrl.GotoLine(line - 1)
        self._ctrl.EnsureVisible(line - 1)

    def find(self, text, flags=None):
        if not text:
            return False
        self._find_text = text
        self._find_flags = flags or 0
        stc_flags = 0
        if self._find_flags & 1:
            stc_flags |= stc.STC_FIND_MATCHCASE
        if self._find_flags & 2:
            stc_flags |= stc.STC_FIND_WHOLEWORD
        if self._find_flags & 8:
            stc_flags |= stc.STC_FIND_REGEXP

        start = self._ctrl.GetCurrentPos()
        end = self._ctrl.GetLength()
        self._ctrl.SetTargetStart(start)
        self._ctrl.SetTargetEnd(end)
        self._ctrl.SetSearchFlags(stc_flags)
        pos = self._ctrl.SearchInTarget(text)
        if pos != -1:
            self._ctrl.SetSelection(pos, pos + len(text))
            self._last_find_start = pos
            self._last_find_end = pos + len(text)
            return True
        if self._find_flags & 4:
            self._ctrl.SetTargetStart(0)
            self._ctrl.SetTargetEnd(start)
            self._ctrl.SetSearchFlags(stc_flags)
            pos = self._ctrl.SearchInTarget(text)
            if pos != -1:
                self._ctrl.SetSelection(pos, pos + len(text))
                self._last_find_start = pos
                self._last_find_end = pos + len(text)
                return True
        return False

    def find_next(self):
        if self._find_text:
            return self.find(self._find_text, self._find_flags)
        return False

    def find_previous(self):
        if not self._find_text:
            return False
        stc_flags = 0
        if self._find_flags & 1:
            stc_flags |= stc.STC_FIND_MATCHCASE
        if self._find_flags & 2:
            stc_flags |= stc.STC_FIND_WHOLEWORD
        if self._find_flags & 8:
            stc_flags |= stc.STC_FIND_REGEXP

        start = self._ctrl.GetSelectionStart()
        self._ctrl.SetTargetStart(start - 1)
        self._ctrl.SetTargetEnd(0)
        self._ctrl.SetSearchFlags(stc_flags)
        pos = self._ctrl.SearchInTarget(self._find_text)
        if pos != -1:
            self._ctrl.SetSelection(pos, pos + len(self._find_text))
            return True
        if self._find_flags & 4:
            self._ctrl.SetTargetStart(self._ctrl.GetLength())
            self._ctrl.SetTargetEnd(start)
            self._ctrl.SetSearchFlags(stc_flags)
            pos = self._ctrl.SearchInTarget(self._find_text)
            if pos != -1:
                self._ctrl.SetSelection(pos, pos + len(self._find_text))
                return True
        return False

    def replace(self, find_text, replace_text, flags=None):
        if self._find_text != find_text:
            self._find_text = find_text
            self._find_flags = flags or 0
        sel_text = self._ctrl.GetSelectedText()
        case_match = True
        if flags and not (flags & 1):
            case_match = sel_text.lower() == find_text.lower()
        else:
            case_match = sel_text == find_text
        if case_match and sel_text:
            self._ctrl.ReplaceSelection(replace_text)
            return True
        return self.find(find_text, flags)

    def replace_all(self, find_text, replace_text, flags=None):
        if not find_text:
            return 0
        stc_flags = 0
        if flags and (flags & 1):
            stc_flags |= stc.STC_FIND_MATCHCASE
        if flags and (flags & 2):
            stc_flags |= stc.STC_FIND_WHOLEWORD
        if flags and (flags & 8):
            stc_flags |= stc.STC_FIND_REGEXP

        count = 0
        self._ctrl.SetTargetStart(0)
        self._ctrl.SetTargetEnd(self._ctrl.GetLength())
        self._ctrl.SetSearchFlags(stc_flags)
        while True:
            pos = self._ctrl.SearchInTarget(find_text)
            if pos == -1:
                break
            self._ctrl.ReplaceTarget(replace_text)
            count += 1
            self._ctrl.SetTargetStart(pos + len(replace_text))
            self._ctrl.SetTargetEnd(self._ctrl.GetLength())
        self._modified = True
        return count

    def apply_settings(self):
        self._apply_all_settings()

    def get_scroll_pos(self):
        return self._ctrl.GetFirstVisibleLine()

    def set_scroll_pos(self, pos):
        line = self._ctrl.DocLineFromVisible(pos)
        self._ctrl.EnsureVisible(line)

    def insert_text_at_cursor(self, text):
        pos = self._ctrl.GetCurrentPos()
        self._ctrl.InsertText(pos, text)
        self._ctrl.SetCurrentPos(pos + len(text))

    def move_line_up(self):
        line = self.get_current_line()
        if line <= 0:
            return
        start = self._ctrl.PositionFromLine(line)
        end = self._ctrl.GetLineEndPosition(line)
        line_text = self._ctrl.GetTextRange(start, end)
        prev_start = self._ctrl.PositionFromLine(line - 1)
        prev_end = self._ctrl.GetLineEndPosition(line - 1)
        prev_text = self._ctrl.GetTextRange(prev_start, prev_end)
        self._ctrl.SetTargetStart(prev_start)
        self._ctrl.SetTargetEnd(end)
        self._ctrl.ReplaceTarget(line_text + "\n" + prev_text)
        self._ctrl.GotoLine(line - 1)

    def move_line_down(self):
        line = self.get_current_line()
        total = self._ctrl.GetLineCount()
        if line >= total - 1:
            return
        start = self._ctrl.PositionFromLine(line)
        end = self._ctrl.GetLineEndPosition(line)
        line_text = self._ctrl.GetTextRange(start, end)
        next_start = self._ctrl.PositionFromLine(line + 1)
        next_end = self._ctrl.GetLineEndPosition(line + 1)
        next_text = self._ctrl.GetTextRange(next_start, next_end)
        self._ctrl.SetTargetStart(start)
        self._ctrl.SetTargetEnd(next_end)
        self._ctrl.ReplaceTarget(next_text + "\n" + line_text)
        self._ctrl.GotoLine(line + 1)

    def indent_line(self):
        line = self.get_current_line()
        use_tabs = self._settings.get("editor", "use_tabs", False)
        tab_width = self._settings.get("editor", "tab_width", 4)
        indent = "	" if use_tabs else " " * tab_width
        self._ctrl.Home()
        pos = self._ctrl.GetCurrentPos()
        self._ctrl.InsertText(pos, indent)
        self._ctrl.SetCurrentPos(pos + len(indent))

    def unindent_line(self):
        line = self.get_current_line()
        start = self._ctrl.PositionFromLine(line)
        text = self._ctrl.GetTextRange(start, start + self._ctrl.GetTabWidth())
        use_tabs = self._settings.get("editor", "use_tabs", False)
        tab_width = self._settings.get("editor", "tab_width", 4)
        if use_tabs and text.startswith("	"):
            self._ctrl.SetTargetStart(start)
            self._ctrl.SetTargetEnd(start + 1)
            self._ctrl.ReplaceTarget("")
        elif text.startswith(" " * tab_width):
            self._ctrl.SetTargetStart(start)
            self._ctrl.SetTargetEnd(start + tab_width)
            self._ctrl.ReplaceTarget("")
        elif text.startswith("  "):
            self._ctrl.SetTargetStart(start)
            self._ctrl.SetTargetEnd(start + 2)
            self._ctrl.ReplaceTarget("")
        elif text.startswith(" "):
            self._ctrl.SetTargetStart(start)
            self._ctrl.SetTargetEnd(start + 1)
            self._ctrl.ReplaceTarget("")

    def duplicate_line(self):
        line = self.get_current_line()
        start = self._ctrl.PositionFromLine(line)
        end = self._ctrl.GetLineEndPosition(line)
        line_text = self._ctrl.GetTextRange(start, end)
        self._ctrl.InsertText(end, "\n" + line_text)

    def delete_line(self):
        line = self.get_current_line()
        start = self._ctrl.PositionFromLine(line)
        next_start = self._ctrl.PositionFromLine(line + 1)
        self._ctrl.SetTargetStart(start)
        self._ctrl.SetTargetEnd(next_start)
        self._ctrl.ReplaceTarget("")

    def to_uppercase(self):
        sel = self._ctrl.GetSelectedText()
        if sel:
            start = self._ctrl.GetSelectionStart()
            end = self._ctrl.GetSelectionEnd()
            self._ctrl.SetTargetStart(start)
            self._ctrl.SetTargetEnd(end)
            self._ctrl.ReplaceTarget(sel.upper())

    def to_lowercase(self):
        sel = self._ctrl.GetSelectedText()
        if sel:
            start = self._ctrl.GetSelectionStart()
            end = self._ctrl.GetSelectionEnd()
            self._ctrl.SetTargetStart(start)
            self._ctrl.SetTargetEnd(end)
            self._ctrl.ReplaceTarget(sel.lower())

    def toggle_fold(self, line):
        self._ctrl.ToggleFold(line)

    def fold_all(self):
        self._ctrl.FoldAll(stc.STC_FOLDACTION_CONTRACT)

    def unfold_all(self):
        self._ctrl.FoldAll(stc.STC_FOLDACTION_EXPAND)

    def set_file(self, file_path):
        if self._doc:
            self._doc.file_path = file_path
        self._update_lexer_for_file(file_path)
