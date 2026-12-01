"""gettext-backed translation loading for XPad.

Importing this module immediately installs a `NullTranslations` object as the
builtin `_()` so every other module can call `_("Some string")` at any point
(including as a default-argument expression evaluated at import time) without
risking a `NameError` before the real language catalog is chosen. Call
`install_language()` once the user's preferred language is known (XPadApp does
this at startup, right after Settings is loaded) to swap in the real catalog.
"""

from __future__ import annotations

import gettext
import locale
import sys
from pathlib import Path
from core.util.functions import is_frozen

# Install a passthrough `_` into builtins right away so `_("...")` is always
# callable, even for code that runs before install_language() is called.
gettext.NullTranslations().install()

DOMAIN = "XPadDomain"

# Supported UI languages: code -> native display name.
SUPPORTED_LANGUAGES = {
    "system": "System default",
    "en": "English",
    "es": "Español",
    "fr": "Français",
    "ar": "العربية",
}

# Languages that read right-to-left. Full RTL layout mirroring is out of scope
# for this pass (see xpad-adaptation-report.md); this is used only to flag it.
RTL_LANGUAGES = {"ar"}

_active_language = "en"


def get_lang_dir() -> Path:
    """Directory containing <lang>/LC_MESSAGES/XPadDomain.mo catalogs.

    Dev mode: <project root>/lang (this file lives at src/core/util/i18n.py,
    so the project root is three levels up from src/).
    Frozen (Nuitka standalone): tasks.py's `compile` task copies the project's
    lang/ folder next to the built executable, so it's the exe's own directory.
    """
    if is_frozen():
        return Path(sys.argv[0]).resolve().parent / "lang"
    return Path(__file__).resolve().parents[3] / "lang"


def _detect_system_language() -> str:
    try:
        lang_code, _enc = locale.getlocale()
    except Exception:
        lang_code = None
    if not lang_code:
        try:
            lang_code = locale.getdefaultlocale()[0]  # noqa: deprecated, best-effort fallback
        except Exception:
            lang_code = None
    if not lang_code:
        return "en"
    short = lang_code.split("_")[0].split("-")[0].lower()
    return short if short in SUPPORTED_LANGUAGES else "en"


def install_language(lang_code: str | None) -> str:
    """Load and install the catalog for lang_code, returning the resolved code.

    lang_code of None or "system" resolves via the OS locale, falling back to
    English when unsupported or when no compiled catalog is found (English has
    no .mo file -- msgids are the English text, so NullTranslations is correct
    for it).
    """
    global _active_language

    resolved = lang_code or "system"
    if resolved == "system":
        resolved = _detect_system_language()
    if resolved not in SUPPORTED_LANGUAGES:
        resolved = "en"

    if resolved == "en":
        gettext.NullTranslations().install()
        _active_language = "en"
        return "en"

    lang_dir = get_lang_dir()
    translation = gettext.translation(
        DOMAIN, localedir=str(lang_dir), languages=[resolved], fallback=True
    )
    translation.install()
    _active_language = resolved
    return resolved


def get_active_language() -> str:
    return _active_language


def is_rtl(lang_code: str | None = None) -> bool:
    return (lang_code or _active_language) in RTL_LANGUAGES
