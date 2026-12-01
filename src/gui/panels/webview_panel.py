import wx
import wx.html2
from core.html_view.renderer import HTMLRenderer
from core.config.settings import Settings


class WebViewPanel(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        self._renderer = HTMLRenderer()
        self._settings = Settings.get_instance()
        self._browser = None
        self._is_markdown = True
        self._sizer = wx.BoxSizer(wx.VERTICAL)
        self._create_browser()
        self.SetSizer(self._sizer)

    def _create_browser(self):
        try:
            self._browser = wx.html2.WebView.New(self)
            self._browser.SetName(_("Preview"))
            self._sizer.Add(self._browser, 1, wx.EXPAND)
        except Exception:
            self._browser = None
            msg = wx.StaticText(self, label=_("Preview is unavailable: WebView2 could not be initialized."))
            msg.SetName(_("Preview unavailable"))
            self._sizer.Add(msg, 1, wx.EXPAND | wx.ALL, 20)

    def render_preview(self, content, is_markdown=True, is_html=False):
        self._is_markdown = is_markdown
        theme = self._settings.get("general", "theme", "system")
        dark = False
        if theme == "dark":
            dark = True
        elif theme == "system":
            try:
                dark = wx.SystemSettings.GetAppearance().IsDark()
            except Exception:
                dark = False
        html = self._renderer.render(content, is_markdown=is_markdown, is_html=is_html, dark_theme=dark)
        if self._browser:
            self._browser.SetPage(html, "")

    def clear(self):
        if self._browser:
            self._browser.SetPage("", "")

    def get_focus_target(self):
        return self._browser
