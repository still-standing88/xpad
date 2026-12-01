import wx
import wx.adv
from app_info import (
    APP_NAME, APP_VERSION, APP_AUTHOR, APP_DESCRIPTION, APP_LICENSE, APP_PUBLISHER,
    APP_COPYRIGHT, APP_WEBSITE, APP_SUPPORT_EMAIL,
)


class AboutDialog(wx.Dialog):
    def __init__(self, parent):
        super().__init__(parent, title=_("About {app}").format(app=APP_NAME))
        self._create_ui()

    def _create_ui(self):
        sizer = wx.BoxSizer(wx.VERTICAL)

        title = wx.StaticText(self, label=APP_NAME)
        font = title.GetFont()
        font.SetPointSize(18)
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(font)
        sizer.Add(title, 0, wx.ALIGN_CENTER | wx.TOP, 20)

        version = wx.StaticText(self, label=_("Version {version}").format(version=APP_VERSION))
        font2 = version.GetFont()
        font2.SetPointSize(10)
        version.SetFont(font2)
        sizer.Add(version, 0, wx.ALIGN_CENTER | wx.TOP, 5)

        sizer.Add(wx.StaticLine(self), 0, wx.EXPAND | wx.ALL, 15)

        desc = wx.StaticText(self, label=APP_DESCRIPTION)
        desc.Wrap(350)
        sizer.Add(desc, 0, wx.ALIGN_CENTER | wx.LEFT | wx.RIGHT, 20)

        author = wx.StaticText(self, label=_("By {author}").format(author=APP_AUTHOR))
        sizer.Add(author, 0, wx.ALIGN_CENTER | wx.TOP, 10)

        license_text = wx.StaticText(self, label=_("License: {license}").format(license=APP_LICENSE))
        sizer.Add(license_text, 0, wx.ALIGN_CENTER | wx.TOP, 5)
        publisher = wx.StaticText(self, label=_("Published by {publisher}").format(publisher=APP_PUBLISHER))
        copyright_text = wx.StaticText(self, label=APP_COPYRIGHT)
        website = wx.adv.HyperlinkCtrl(self, wx.ID_ANY, _("Project website"), APP_WEBSITE)
        support = wx.adv.HyperlinkCtrl(self, wx.ID_ANY, APP_SUPPORT_EMAIL, f"mailto:{APP_SUPPORT_EMAIL}")
        for control in (publisher, copyright_text, website, support):
            sizer.Add(control, 0, wx.ALIGN_CENTER | wx.TOP, 5)

        sizer.Add(wx.StaticLine(self), 0, wx.EXPAND | wx.ALL, 15)

        ok_btn = wx.Button(self, wx.ID_OK)
        sizer.Add(ok_btn, 0, wx.ALIGN_CENTER | wx.BOTTOM, 15)

        self.SetSizerAndFit(sizer)
