import logging
import os
import sys
import tempfile
from pathlib import Path
from threading import Event, Thread

import wx

from core.updates import PACKAGE_KINDS, UpdateCancelled, UpdateClient, release_platform
from core.util.functions import is_frozen


def is_msi_install():
    if sys.platform != "win32" or not is_frozen():
        return False

    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\XPad Team\XPad") as key:
            directory, _value_type = winreg.QueryValueEx(key, "InstallDir")
        return Path(sys.argv[0]).resolve() == (Path(directory) / "XPad.exe").resolve()
    except OSError:
        return False


class UpdateController:
    def __init__(self, parent):
        self._parent = parent
        self._client = UpdateClient(os.environ.get("XPAD_GITHUB_TOKEN", ""))
        self._dialog = None
        self._busy = False

    def check(self, automatic=False):
        if self._busy:
            return
        if release_platform() not in PACKAGE_KINDS:
            self._message(_("XPad does not publish updates for this platform."), wx.ICON_INFORMATION)
            return
        self._operate(_("Checking GitHub Releases…"),
                      lambda cancel, progress: self._client.check(cancel=cancel), self._found, automatic)

    def _message(self, text, icon):
        wx.MessageBox(text, _("XPad Updates"), wx.OK | icon, self._parent)

    def _operate(self, message, work, done, automatic=False):
        self._busy = True
        self._automatic = automatic
        self._cancel = Event()
        self._percent = None
        if not automatic:
            self._dialog = wx.ProgressDialog(_("XPad Updates"), message, maximum=101,
                                             parent=self._parent, style=wx.PD_APP_MODAL | wx.PD_CAN_ABORT)
            self._timer = wx.Timer(self._dialog)
            self._dialog.Bind(wx.EVT_TIMER, self._tick, self._timer)
            self._timer.Start(120)

        def report(total, size):
            self._percent = total * 100 // size

        def run():
            try:
                result = work(self._cancel, report)
            except UpdateCancelled:
                wx.CallAfter(self._finish, None, None, None)
            except Exception as error:
                logging.getLogger(__name__).warning("Update failed: %s", error)
                wx.CallAfter(self._finish, None, error, None)
            else:
                wx.CallAfter(self._finish, result, None, done)

        Thread(target=run, daemon=True).start()

    def _tick(self, event):
        if self._percent is None:
            active, _skipped = self._dialog.Pulse()
        else:
            active, _skipped = self._dialog.Update(self._percent)
        if not active:
            self._cancel.set()
            self._timer.Stop()
            self._dialog.Hide()

    def _finish(self, result, error, done):
        if self._dialog:
            self._timer.Stop()
            self._dialog.Destroy()
            self._dialog = None
        self._busy = False
        if self._cancel.is_set() or not self._parent:
            return
        if self._automatic and (not result or not self._parent.IsEnabled()):
            return
        if error:
            self._message(_("Update failed.\n\n{error}").format(error=error), wx.ICON_ERROR)
        elif done:
            done(result)

    def _found(self, release):
        if release is None:
            self._message(_("XPad is up to date."), wx.ICON_INFORMATION)
            return
        installed = is_msi_install() and "msi" in release.packages
        kind = "msi" if installed else next((name for name in ("zip", "dmg", "tar.gz")
                                             if name in release.packages), "msi")
        formats = {"msi": _("installer"), "zip": _("portable ZIP"),
                   "dmg": _("disk image"), "tar.gz": _("Linux archive")}
        prompt = _("XPad {version} is available. Download the signed {package}?").format(
            version=release.version, package=formats[kind])
        if wx.MessageBox(prompt, _("XPad Updates"), wx.YES_NO | wx.ICON_QUESTION, self._parent) != wx.YES:
            return
        if installed:
            directory = tempfile.mkdtemp(prefix="XPad-update-")
        else:
            with wx.DirDialog(self._parent, _("Choose a folder for the verified download"),
                              style=wx.DD_DEFAULT_STYLE | wx.DD_DIR_MUST_EXIST) as dialog:
                if dialog.ShowModal() != wx.ID_OK:
                    return
                directory = dialog.GetPath()
        self._operate(_("Downloading and verifying the update…"),
                      lambda cancel, progress: self._client.download(
                          release, kind, directory, cancel=cancel, progress=progress),
                      self._offer_install if installed else self._downloaded)

    def _downloaded(self, path):
        self._message(_("Verified download saved to\n{path}").format(path=path), wx.ICON_INFORMATION)

    def _offer_install(self, path):
        prompt = _("The installer was verified. Close XPad and run it now?")
        if wx.MessageBox(prompt, _("XPad Updates"), wx.YES_NO | wx.ICON_QUESTION, self._parent) != wx.YES:
            self._downloaded(path)
            return
        try:
            if not self._parent.install_update(path):
                self._downloaded(path)
        except OSError as error:
            self._message(_("Could not start the installer.\n{error}").format(error=error), wx.ICON_ERROR)
