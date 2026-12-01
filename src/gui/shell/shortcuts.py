from dataclasses import dataclass

import wx


MODIFIERS = (("Ctrl", wx.MOD_CONTROL), ("Alt", wx.MOD_ALT),
             ("Shift", wx.MOD_SHIFT), ("Meta", wx.MOD_META))
NAMED_KEYS = {
    "Up": wx.WXK_UP, "Down": wx.WXK_DOWN, "Left": wx.WXK_LEFT, "Right": wx.WXK_RIGHT,
    "Enter": wx.WXK_RETURN, "Tab": wx.WXK_TAB, "Space": wx.WXK_SPACE,
    "Delete": wx.WXK_DELETE, "Backspace": wx.WXK_BACK, "Escape": wx.WXK_ESCAPE,
    "Home": wx.WXK_HOME, "End": wx.WXK_END, "PageUp": wx.WXK_PAGEUP,
    "PageDown": wx.WXK_PAGEDOWN, "Insert": wx.WXK_INSERT,
    **{f"F{number}": wx.WXK_F1 + number - 1 for number in range(1, 25)},
}
PRINTABLE_KEYS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-=[]\\;',./`"
KEY_CODES = {**NAMED_KEYS, **{key: ord(key) for key in PRINTABLE_KEYS}}
KEY_NAMES = {code: name for name, code in KEY_CODES.items()}
KEY_ALIASES = {name.casefold(): name for name in KEY_CODES}
KEY_ALIASES.update({"return": "Enter", "esc": "Escape", "del": "Delete",
                    "pgup": "PageUp", "pgdn": "PageDown", "ins": "Insert"})
MODIFIER_CODES = {name.casefold(): flag for name, flag in MODIFIERS}
MODIFIER_CODES.update({"control": wx.MOD_CONTROL, "cmd": wx.MOD_CONTROL,
                       "command": wx.MOD_CONTROL})
SHIFTED_KEYS = dict(zip("~!@#$%^&*()_+{}|:\"<>?", "`1234567890-=[]\\;',./"))
MODIFIER_MASK = wx.MOD_CONTROL | wx.MOD_ALT | wx.MOD_SHIFT | wx.MOD_META
_WINDOWS_SYSTEM_KEYS = {
    (wx.MOD_ALT, wx.WXK_TAB), (wx.MOD_ALT | wx.MOD_SHIFT, wx.WXK_TAB),
    (wx.MOD_ALT, wx.WXK_ESCAPE), (wx.MOD_ALT, wx.WXK_SPACE), (wx.MOD_ALT, wx.WXK_F4),
    (wx.MOD_CONTROL, wx.WXK_ESCAPE), (wx.MOD_CONTROL | wx.MOD_SHIFT, wx.WXK_ESCAPE),
    (wx.MOD_CONTROL | wx.MOD_ALT, wx.WXK_DELETE),
}
NUMBER_PAD_KEYS = {
    wx.WXK_NUMPAD_ENTER: wx.WXK_RETURN,
    wx.WXK_NUMPAD_ADD: ord("+"),
    wx.WXK_NUMPAD_SUBTRACT: ord("-"),
    **{wx.WXK_NUMPAD0 + number: ord(str(number)) for number in range(10)},
}


@dataclass(frozen=True)
class Shortcut:
    modifiers: int
    key: int

    def __str__(self):
        return "+".join([name for name, flag in MODIFIERS if self.modifiers & flag]
                        + [KEY_NAMES[self.key]])


def _validate(modifiers, key):
    is_function_key = wx.WXK_F1 <= key <= wx.WXK_F24
    has_command_modifier = modifiers & (wx.MOD_CONTROL | wx.MOD_ALT | wx.MOD_META)
    if not is_function_key and not has_command_modifier:
        raise ValueError(_("Use Ctrl, Alt, or Meta with the key, or choose a function key."))
    if wx.Platform == "__WXMSW__" and (
        modifiers & wx.MOD_META or (modifiers, key) in _WINDOWS_SYSTEM_KEYS
    ):
        raise ValueError(_("Windows reserves this shortcut. Choose a different key combination."))
    return Shortcut(modifiers, key)


def _normalize_key(modifiers, key):
    if 0 < key < 128:
        name = chr(key)
        if name in SHIFTED_KEYS:
            return modifiers | wx.MOD_SHIFT, ord(SHIFTED_KEYS[name])
        return modifiers, ord(name.upper())
    return modifiers, key


def parse_shortcut(text):
    text = text.strip()
    if not text:
        return None
    if text.endswith("++"):
        parts = text[:-2].split("+") + ["+"]
    else:
        parts = text.split("+")
    modifiers = 0
    for part in parts[:-1]:
        flag = MODIFIER_CODES.get(part.strip().casefold(), 0)
        if not flag or modifiers & flag:
            raise ValueError(_("Use one key and list each modifier only once."))
        modifiers |= flag
    key = parts[-1].strip()
    if key in SHIFTED_KEYS:
        modifiers, code = _normalize_key(modifiers, ord(key))
    elif key.casefold() in KEY_ALIASES:
        code = KEY_CODES[KEY_ALIASES[key.casefold()]]
    else:
        raise ValueError(_("Use a letter, digit, punctuation, navigation, or function key."))
    return _validate(modifiers, code)


def event_shortcut(event):
    key = event.GetKeyCode()
    modifiers = event.GetModifiers() & MODIFIER_MASK
    if key == wx.WXK_NONE:
        key = event.GetUnicodeKey()
    if key in NUMBER_PAD_KEYS:
        key = NUMBER_PAD_KEYS[key]
    modifiers, key = _normalize_key(modifiers, key)
    if key in KEY_NAMES:
        return Shortcut(modifiers, key)
    return None


def captured_shortcut(event):
    shortcut = event_shortcut(event)
    if shortcut is not None:
        return _validate(shortcut.modifiers, shortcut.key)
    return None
