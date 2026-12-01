import copy
import wx.stc as stc

SYNTAX_STYLES = {
    "default": {"fore": "#000000", "back": "#FFFFFF", "bold": False, "italic": False, "size": 10, "face": "Consolas"},
    "line_number": {"fore": "#808080", "back": "#F0F0F0", "bold": False, "italic": False},
    "current_line": {"back": "#E8E8FF"},
    "selection": {"back": "#C0C0FF"},
    "keyword": {"fore": "#0000FF", "bold": True, "italic": False},
    "keyword2": {"fore": "#800080", "bold": True, "italic": False},
    "string": {"fore": "#008000", "bold": False, "italic": False},
    "number": {"fore": "#FF8000", "bold": False, "italic": False},
    "comment": {"fore": "#808080", "bold": False, "italic": True},
    "operator": {"fore": "#000080", "bold": False, "italic": False},
    "identifier": {"fore": "#000000", "bold": False, "italic": False},
    "brace_good": {"fore": "#0000FF", "bold": True, "italic": False},
    "brace_bad": {"fore": "#FF0000", "bold": True, "italic": False},
    "whitespace": {"fore": "#C0C0C0", "bold": False, "italic": False},
    "long_line": {"back": "#FFF0F0"},
    "markdown_header": {"fore": "#0000FF", "bold": True, "size": 0},
    "markdown_bold": {"fore": "#000000", "bold": True},
    "markdown_italic": {"fore": "#000000", "italic": True},
    "markdown_link": {"fore": "#0000FF", "underline": True},
    "markdown_code": {"fore": "#008000", "back": "#F0F0F0"},
    "markdown_quote": {"fore": "#808080", "italic": True},
    "markdown_list": {"fore": "#800080", "bold": True},
}

MARKDOWN_KEYWORDS = [
    "title", "author", "date", "toc", "highlight", "note", "warning",
    "tip", "important", "caution",
]

MARKDOWN_HEADER_KEYWORDS = [
    "#", "##", "###", "####", "#####", "######",
]

PYTHON_KEYWORDS = [
    "False", "None", "True", "and", "as", "assert", "async", "await",
    "break", "class", "continue", "def", "del", "elif", "else", "except",
    "finally", "for", "from", "global", "if", "import", "in", "is",
    "lambda", "nonlocal", "not", "or", "pass", "raise", "return",
    "try", "while", "with", "yield",
]

JSON_KEYWORDS = ["true", "false", "null"]

JS_KEYWORDS = [
    "async", "await", "break", "case", "catch", "class", "const",
    "continue", "debugger", "default", "delete", "do", "else", "enum",
    "export", "extends", "false", "finally", "for", "function", "if",
    "import", "in", "instanceof", "let", "new", "null", "return",
    "super", "switch", "this", "throw", "true", "try", "typeof",
    "var", "void", "while", "with", "yield",
]

CPP_KEYWORDS = [
    "auto", "break", "case", "char", "const", "continue", "default",
    "do", "double", "else", "enum", "extern", "float", "for", "goto",
    "if", "int", "long", "register", "return", "short", "signed",
    "sizeof", "static", "struct", "switch", "typedef", "union",
    "unsigned", "void", "volatile", "while", "bool", "class",
    "namespace", "public", "private", "protected", "virtual",
    "template", "typename", "include", "define",
]

HTML_KEYWORDS = [
    "html", "head", "body", "div", "span", "p", "a", "img", "ul", "ol",
    "li", "table", "tr", "td", "th", "form", "input", "button",
    "script", "style", "link", "meta", "title", "h1", "h2", "h3",
    "h4", "h5", "h6", "section", "article", "nav", "header", "footer",
]

MARKDOWN_EXTENSIONS = [".md", ".markdown", ".mkd", ".mdown", ".mkdn", ".mdwn", ".mdtxt", ".mdtext"]

PLAINTEXT_EXTENSIONS = [".txt", ".log", ".csv", ".tsv", ".ini", ".cfg", ".conf", ".yaml", ".yml", ".toml", ".json", ".xml", ".html", ".css", ".js", ".py", ".rb", ".sh", ".bat", ".ps1", ".sql", ".java", ".c", ".cpp", ".h", ".hpp", ".cs", ".go", ".rs", ".swift", ".kt", ".ts", ".tsx", ".jsx", ".vue", ".svelte", ".r", ".R", ".lua", ".pl", ".php"]

MARKDOWN_LEXER = stc.STC_LEX_MARKDOWN
CONTAINER_LEXER = stc.STC_LEX_CONTAINER
NULL_LEXER = stc.STC_LEX_NULL
PYTHON_LEXER = stc.STC_LEX_PYTHON
HTML_LEXER = stc.STC_LEX_HTML
CSS_LEXER = stc.STC_LEX_CSS
JSON_LEXER = stc.STC_LEX_JSON
CPP_LEXER = stc.STC_LEX_CPP

EXTENSION_LEXER_MAP = {
    **{ext: MARKDOWN_LEXER for ext in MARKDOWN_EXTENSIONS},
    ".py": PYTHON_LEXER, ".pyw": PYTHON_LEXER,
    ".html": HTML_LEXER, ".htm": HTML_LEXER, ".xml": HTML_LEXER, ".xhtml": HTML_LEXER,
    ".css": CSS_LEXER, ".less": CSS_LEXER, ".scss": CSS_LEXER,
    ".json": JSON_LEXER,
    ".js": JSON_LEXER, ".jsx": JSON_LEXER, ".ts": JSON_LEXER, ".tsx": JSON_LEXER,
    ".vue": HTML_LEXER, ".svelte": HTML_LEXER,
    ".c": CPP_LEXER, ".cpp": CPP_LEXER, ".cc": CPP_LEXER, ".cxx": CPP_LEXER,
    ".h": CPP_LEXER, ".hpp": CPP_LEXER, ".cs": CPP_LEXER,
    ".java": CPP_LEXER, ".go": CPP_LEXER, ".rs": CPP_LEXER,
    ".swift": CPP_LEXER, ".kt": CPP_LEXER, ".php": HTML_LEXER,
    ".rb": PYTHON_LEXER, ".pl": PYTHON_LEXER, ".sh": PYTHON_LEXER, ".ps1": PYTHON_LEXER,
    ".r": CPP_LEXER, ".lua": CPP_LEXER,
}

LEXER_KEYWORD_MAP = {
    MARKDOWN_LEXER: {0: MARKDOWN_HEADER_KEYWORDS, 1: MARKDOWN_KEYWORDS},
    PYTHON_LEXER: {0: PYTHON_KEYWORDS},
    JSON_LEXER: {0: JSON_KEYWORDS + JS_KEYWORDS},
    HTML_LEXER: {0: HTML_KEYWORDS},
    CPP_LEXER: {0: CPP_KEYWORDS},
}

STYLE_DEFAULT = stc.STC_STYLE_DEFAULT
STYLE_LINENUMBER = stc.STC_STYLE_LINENUMBER
STYLE_BRACELIGHT = stc.STC_STYLE_BRACELIGHT
STYLE_BRACEBAD = stc.STC_STYLE_BRACEBAD
STYLE_CONTROLCHAR = stc.STC_STYLE_CONTROLCHAR
STYLE_INDENTGUIDE = stc.STC_STYLE_INDENTGUIDE

MARKDOWN_STYLE_DEFAULT = 0
MARKDOWN_STYLE_LINE_BEGIN = 1
MARKDOWN_STYLE_STRONG1 = 2
MARKDOWN_STYLE_STRONG2 = 3
MARKDOWN_STYLE_EM1 = 4
MARKDOWN_STYLE_EM2 = 5
MARKDOWN_STYLE_HEADER1 = 6
MARKDOWN_STYLE_HEADER2 = 7
MARKDOWN_STYLE_HEADER3 = 8
MARKDOWN_STYLE_HEADER4 = 9
MARKDOWN_STYLE_HEADER5 = 10
MARKDOWN_STYLE_HEADER6 = 11
MARKDOWN_STYLE_PRECHAR = 12
MARKDOWN_STYLE_ULIST_ITEM = 13
MARKDOWN_STYLE_OLIST_ITEM = 14
MARKDOWN_STYLE_BLOCKQUOTE = 15
MARKDOWN_STYLE_STRIKEOUT = 16
MARKDOWN_STYLE_HRULE = 17
MARKDOWN_STYLE_LINK = 18
MARKDOWN_STYLE_CODE = 19
MARKDOWN_STYLE_CODE2 = 20
MARKDOWN_STYLE_CODEBK = 21

THEME_DARK = {
    "default": {"fore": "#D4D4D4", "back": "#1E1E1E"},
    "line_number": {"fore": "#858585", "back": "#1E1E1E"},
    "current_line": {"back": "#2A2A2A"},
    "selection": {"back": "#264F78"},
    "keyword": {"fore": "#569CD6"},
    "keyword2": {"fore": "#C586C0"},
    "string": {"fore": "#CE9178"},
    "number": {"fore": "#B5CEA8"},
    "comment": {"fore": "#6A9955"},
    "operator": {"fore": "#D4D4D4"},
    "brace_good": {"fore": "#FFCC00"},
    "brace_bad": {"fore": "#FF3333"},
    "whitespace": {"fore": "#3B3B3B"},
    "long_line": {"back": "#3B1E1E"},
    "markdown_header": {"fore": "#569CD6"},
    "markdown_bold": {"fore": "#D4D4D4"},
    "markdown_italic": {"fore": "#D4D4D4"},
    "markdown_link": {"fore": "#4EC9B0"},
    "markdown_code": {"fore": "#CE9178", "back": "#2D2D2D"},
    "markdown_quote": {"fore": "#6A9955"},
    "markdown_list": {"fore": "#C586C0"},
}

THEME_LIGHT = copy.deepcopy(SYNTAX_STYLES)
