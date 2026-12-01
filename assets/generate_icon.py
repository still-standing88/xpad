import os
import wx


def draw_icon(size):
    bmp = wx.Bitmap(size, size)
    dc = wx.MemoryDC(bmp)
    dc.SetBackground(wx.Brush(wx.Colour(0, 120, 212)))
    dc.Clear()
    dc.SetTextForeground(wx.WHITE)
    font_size = int(size * 0.6)
    font = wx.Font(font_size, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD)
    dc.SetFont(font)
    text = "X"
    tw, th = dc.GetTextExtent(text)
    dc.DrawText(text, (size - tw) // 2, (size - th) // 2)
    dc.SelectObject(wx.NullBitmap)
    return bmp


def main():
    app = wx.App()
    out_dir = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(out_dir, "icon.ico")
    bmp = draw_icon(256)
    bmp.SaveFile(out_path, wx.BITMAP_TYPE_ICO)
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
