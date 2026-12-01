import sys
import os

# Import first: installs a passthrough `_()` into builtins so every module
# that calls _("...") -- including at import time -- has it available before
# the real language catalog is loaded below.
from core.util.i18n import install_language

import wx
from app_info import APP_NAME
from core.config.settings import Settings
from core.config.key_config import KeyConfig
from core.session import SessionHandler, Cache
from core.util.functions import is_frozen


class XPadApp(wx.App):
    def OnInit(self):
        self.SetAppName(APP_NAME)
        settings = Settings.get_instance()
        install_language(settings.get("general", "language", "system"))

        # Imported here, not at module load time: every gui.* module (menus,
        # dialogs, settings panels) builds its user-facing strings -- some at
        # import time, e.g. the settings panel field-label table -- via _().
        # Deferring the import until after install_language() runs means those
        # strings pick up the real saved language instead of always freezing
        # to English/identity at process start.
        from gui.main_window import MainWindow

        KeyConfig.get_instance()
        SessionHandler.get_instance()
        Cache.get_instance().clean_old_snapshots()

        frame = MainWindow()
        self.SetTopWindow(frame)
        frame.Show()

        if len(sys.argv) > 1:
            for arg in sys.argv[1:]:
                if os.path.isfile(arg):
                    frame._open_file(os.path.abspath(arg))

        if sys.platform == "win32" and is_frozen() and settings.get("general", "auto_check_for_updates"):
            wx.CallAfter(frame.check_for_updates, True)

        return True


def main():
    app = XPadApp()
    app.MainLoop()


if __name__ == "__main__":
    main()
