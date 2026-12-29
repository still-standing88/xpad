# XPad

[Download the latest release](https://github.com/still-standing88/xpad/releases/latest)

XPad is a wxPython editor for plain text, Markdown, and source files. It has a basic text editor and a syntax editor based on Scintilla.

## Text editing

- Open documents in tabs, reopen closed files, or restore a previous session. XPad detects encodings and outside file changes and supports backups, draft recovery, and configurable autosave.
- Find and replace supports literal and regex search, case and whole-word matching, and replace all. Navigate to a line and column, insert a timestamp, or change wrapping and zoom.
- The syntax editor adds highlighting, line numbers, folding, indentation guides, brace matching, autocomplete, and snippet profiles. Markdown and HTML files have a preview pane.
- **Edit → Word Count** (Ctrl+Shift+C) counts the selection when there is one and the whole document otherwise. It uses the Python standard library, with a single-pass Unicode scan and an ASCII fast path. Contractions, hyphenated words, and decimal/grouped numbers count as single tokens. Scripts that normally omit spaces may need dictionary-based segmentation for linguistic word counts.
- **Edit → Transform Text** includes line movement, indent and unindent, duplicate and delete, case conversion, trimming trailing spaces and tabs, case-insensitive line sorting, and removing exact duplicate lines while keeping the first occurrence. The last three operate on the selection or, with no selection, the whole document.

Ideas for future text commands include normalizing line endings and indentation, formatting or minifying JSON, extracting regex matches into a new tab, reflowing selected paragraphs, and rectangular selection.

## Keyboard shortcuts

Open **Options → Manage Hotkeys**. Filter by command, category, or key. Select a command, type a chord or choose **Capture key**, then click **Apply** or **OK**. Double-click a command to start capturing. **Enabled** retains a binding for later reuse. **Clear** empties it. **Reset to Defaults** prepares the defaults for the next Apply or OK. Cancel closes the dialog and discards edits made since the last Apply.

XPad saves the bindings to `~/.XPad/key_config.json`. Shortcut changes take effect immediately. A binding can be a function key or a single key with modifiers such as Ctrl and Alt. The manager flags conflicts and rejects Windows system shortcuts it cannot receive.

## Running from source

Use Python 3.12 and activate a virtual environment. On Windows, use PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m invoke translate-compile
python src/app.py
```

On macOS or Linux, use `python3.12 -m venv .venv` and `source .venv/bin/activate`. On Ubuntu 24.04 x64, install `libgtk-3-0t64`, `libwebkit2gtk-4.1-0`, and `libsdl2-2.0-0`, then add `--find-links https://extras.wxpython.org/wxPython4/extras/linux/gtk3/ubuntu-24.04/` to the pip command for the native wxGTK wheel.

Run the tests with `python -m unittest discover -s tests` after setting `PYTHONPATH` to `src`.

## Builds and releases

GitHub Actions builds and smoke-tests XPad on Windows x64, macOS Intel and Apple Silicon, and Ubuntu 24.04 x64. The release provides a Windows per-user MSI and portable ZIP, a macOS DMG for each architecture, and a Linux tar archive. Extract the Linux archive and run `app.dist/XPad` from its extracted directory.

The Windows MSI installs to `%APPDATA%\Joybytes\XPad` by default (`C:\Users\<user>\AppData\Roaming\Joybytes\XPad`). The installer lets you choose a different folder and remembers it for later installations.

Set `APP_VERSION` in `src/app_info.py` before tagging a new version. A matching `v<APP_VERSION>` tag triggers the full build and release. You can also run **Build and Release** manually to generate build artifacts. Select **Publish the app version from the default branch** to publish the tested build and create its tag when needed. The publish job needs the repository secret `XPAD_RELEASE_KEY`, which must match the public key bundled with XPad.

For a native build, run `python -m invoke compile`. On Windows, the build needs MSVC C++ Build Tools, and MSI packaging needs WiX Toolset 3.14 on PATH. On Ubuntu, the build needs `build-essential` and `patchelf`. Run `python scripts/package_release.py package` to package the build or `python -m invoke release --key <private-key-path>` to also sign a native update manifest. Outputs go to `build/dist/release`.

**About → Check for Updates** looks up the public release for your OS and architecture and verifies the manifest signature and package SHA-256. MSI installations can launch the verified installer. Other builds save the verified archive or disk image. Enable automatic checks under **Options → Settings → General**.

The release workflow signs the update manifests with RSA-PSS. For Windows Authenticode, a local signer can set `XPAD_SIGNTOOL_THUMBPRINT` for a certificate in their Windows certificate store. The distributed macOS builds use Nuitka's ad-hoc signature and may require approval in macOS Privacy & Security before first launch.

## License and support

XPad is published by Joybytes and authored by Still Standing. The current distribution is licensed under GPL-3.0-or-later. The original XPad MIT notice is preserved in `LICENSES/MIT.txt`. The MSI license is generated from the repository licenses and the app metadata. Contact support@joybytes.dev or use the GitHub issue tracker.
