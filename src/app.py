import sys
import os
import json
from pathlib import Path

# Import first: installs a passthrough `_()` into builtins so every module
# that calls _("...") -- including at import time -- has it available before
# the real language catalog is loaded below.
from core.util.i18n import get_lang_dir, install_language

import wx
from app_info import APP_NAME, APP_VERSION
from core.config.settings import Settings
from core.config.key_config import KeyConfig
from core.session import SessionHandler, Cache
from core.util.functions import is_frozen


class XPadApp(wx.App):
    def __init__(self, smoke_result=None):
        self.smoke_result = smoke_result
        self.smoke_passed = False
        super().__init__(redirect=False)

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

        if self.smoke_result is not None:
            wx.CallAfter(self._smoke_test, frame)
            return True

        if len(sys.argv) > 1:
            for arg in sys.argv[1:]:
                if os.path.isfile(arg):
                    frame._open_file(os.path.abspath(arg))

        if is_frozen() and settings.get("general", "auto_check_for_updates"):
            wx.CallAfter(frame.check_for_updates, True)

        return True

    def _smoke_test(self, frame):
        from gui.dialogs.key_config_dialog import KeyConfigDialog

        report = {"passed": False, "version": APP_VERSION, "frozen": is_frozen()}
        try:
            editor = frame._get_current_editor()
            editor.set_text("Packaged XPad")
            if editor.get_text() != "Packaged XPad":
                raise RuntimeError("The editor did not load its test text.")
            if not (get_lang_dir() / "fr" / "LC_MESSAGES" / "XPadDomain.mo").is_file():
                raise RuntimeError("The packaged translation catalog is missing.")
            with KeyConfigDialog(frame, frame._menu_bar.shortcut_actions, frame._menu_bar.refresh_shortcuts):
                pass
            self.smoke_passed = report["passed"] = True
        except Exception as error:
            report["error"] = repr(error)
        finally:
            self.smoke_result.write_text(json.dumps(report), encoding="utf-8")
            frame.Destroy()


def main():
    smoke_result = Path(sys.argv[2]) if len(sys.argv) == 3 and sys.argv[1] == "--self-test" else None
    app = XPadApp(smoke_result)
    app.MainLoop()
    return int(smoke_result is not None and not app.smoke_passed)


if __name__ == "__main__":
    sys.exit(main())
