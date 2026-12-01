from core.html_view.markdown import MarkdownProcessor

LIGHT_CSS = """
body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    font-size: 14px;
    line-height: 1.6;
    color: #333;
    background: #fff;
    margin: 16px 24px;
    max-width: 900px;
}
h1, h2, h3, h4, h5, h6 { margin-top: 1.4em; margin-bottom: 0.4em; font-weight: 600; }
h1 { font-size: 1.8em; border-bottom: 1px solid #eee; padding-bottom: 0.3em; }
h2 { font-size: 1.5em; border-bottom: 1px solid #eee; padding-bottom: 0.3em; }
h3 { font-size: 1.25em; }
code { background: #f4f4f4; padding: 2px 6px; border-radius: 3px; font-size: 0.9em; }
pre { background: #f8f8f8; padding: 12px; border-radius: 4px; overflow-x: auto; }
pre code { background: none; padding: 0; }
blockquote { border-left: 4px solid #ddd; margin: 1em 0; padding: 0.5em 1em; color: #666; }
table { border-collapse: collapse; margin: 1em 0; width: 100%; }
th, td { border: 1px solid #ddd; padding: 8px 12px; text-align: left; }
th { background: #f4f4f4; font-weight: 600; }
a { color: #0366d6; text-decoration: none; }
a:hover { text-decoration: underline; }
img { max-width: 100%; }
hr { border: none; border-top: 1px solid #eee; margin: 2em 0; }
"""

DARK_CSS = """
body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    font-size: 14px;
    line-height: 1.6;
    color: #d4d4d4;
    background: #1e1e1e;
    margin: 16px 24px;
    max-width: 900px;
}
h1, h2, h3, h4, h5, h6 { margin-top: 1.4em; margin-bottom: 0.4em; font-weight: 600; color: #e0e0e0; }
h1 { font-size: 1.8em; border-bottom: 1px solid #444; padding-bottom: 0.3em; }
h2 { font-size: 1.5em; border-bottom: 1px solid #444; padding-bottom: 0.3em; }
h3 { font-size: 1.25em; }
code { background: #2d2d2d; padding: 2px 6px; border-radius: 3px; font-size: 0.9em; color: #ce9178; }
pre { background: #1a1a1a; padding: 12px; border-radius: 4px; overflow-x: auto; border: 1px solid #333; }
pre code { background: none; padding: 0; }
blockquote { border-left: 4px solid #555; margin: 1em 0; padding: 0.5em 1em; color: #999; }
table { border-collapse: collapse; margin: 1em 0; width: 100%; }
th, td { border: 1px solid #444; padding: 8px 12px; text-align: left; }
th { background: #2d2d2d; font-weight: 600; }
a { color: #4ec9b0; text-decoration: none; }
a:hover { text-decoration: underline; }
img { max-width: 100%; }
hr { border: none; border-top: 1px solid #444; margin: 2em 0; }
"""


class HTMLRenderer:
    def __init__(self):
        self._md_processor = MarkdownProcessor()

    def render(self, content, is_markdown=True, is_html=False, dark_theme=False):
        if is_markdown:
            body = self._md_processor.to_html(content)
        elif is_html:
            body = content
        else:
            from html import escape
            body = "<pre>" + escape(content) + "</pre>"

        css = DARK_CSS if dark_theme else LIGHT_CSS
        html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>{css}</style>
</head>
<body>{body}</body>
</html>"""
        return html
