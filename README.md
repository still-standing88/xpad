# XPad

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

## Running from source on Windows

Use 64-bit Python 3.12 and PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m invoke translate-compile
python src/app.py
```

Run tests with `$env:PYTHONPATH = "src"` followed by `python -m unittest discover -s tests`.

## Building and signing Windows releases

Install the MSVC C++ build tools and WiX Toolset v3. Put `heat.exe`, `candle.exe`, and `light.exe` on PATH. Set the version in `src/app_info.py` before compiling.

```powershell
python -m invoke compile
python -m invoke release --key "C:\path\to\private_key.pem"
```

The output in `build/dist/release` contains the per-user MSI, the portable ZIP, the update manifest, and its detached RSA-PSS signature. The private key must match the public key embedded in XPad. Keep it outside version control. To Authenticode-sign the executable and MSI as well, install a code-signing certificate and Windows SignTool, then set `XPAD_SIGNTOOL_THUMBPRINT`. Set `XPAD_SIGNTOOL` to the tool path if it is outside PATH. `XPAD_SIGNTOOL_TIMESTAMP` overrides the default RFC 3161 timestamp server.

Publish all four files on one stable GitHub Release tagged `v<APP_VERSION>`. XPad compares the latest release with the installed version and verifies the signature and package SHA-256 before it offers the MSI or saves the portable ZIP. Enable automatic checking under **Options → Settings → General**, or use **About → Check for Updates** at any time. For private GitHub Releases, set `XPAD_GITHUB_TOKEN` before launching XPad to a repository-scoped token with read access to Contents.
