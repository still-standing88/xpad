import wx
from core.config.settings import Settings


class ThemeSwitch:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self._settings = Settings.get_instance()

    def apply_theme(self, window):
        theme = self._settings.get("general", "theme", "system")
        dark = False
        if theme == "dark":
            dark = True
        elif theme == "light":
            dark = False
        else:
            try:
                dark = wx.SystemSettings.GetAppearance().IsDark()
            except Exception:
                dark = False

        if dark:
            self._apply_dark(window)
        else:
            self._apply_light(window)

    def _apply_dark(self, window):
        from gui.constance.styles import DARK_BG, DARK_FG
        try:
            window.SetBackgroundColour(DARK_BG)
            window.SetForegroundColour(DARK_FG)
        except Exception:
            pass
        for child in window.GetChildren():
            self._apply_dark(child)
        window.Refresh()

    def _apply_light(self, window):
        from gui.constance.styles import LIGHT_BG, LIGHT_FG
        try:
            window.SetBackgroundColour(LIGHT_BG)
            window.SetForegroundColour(LIGHT_FG)
        except Exception:
            pass
        for child in window.GetChildren():
            self._apply_light(child)
        window.Refresh()

    def is_dark(self):
        theme = self._settings.get("general", "theme", "system")
        if theme == "dark":
            return True
        elif theme == "light":
            return False
        else:
            try:
                return wx.SystemSettings.GetAppearance().IsDark()
            except Exception:
                return False
