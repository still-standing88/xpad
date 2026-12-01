import markdown
from justhtml import JustHTML, SanitizationPolicy, UrlPolicy, UrlRule, CSS_PRESET_TEXT

ALLOWED_TAGS = [
    "a", "abbr", "acronym", "b", "blockquote", "br", "code", "div",
    "em", "h1", "h2", "h3", "h4", "h5", "h6", "hr", "i", "img",
    "li", "ol", "p", "pre", "span", "strong", "table", "tbody",
    "td", "th", "thead", "tr", "ul", "del", "sup", "sub",
    "details", "summary", "iframe", "section", "article", "dl", "dt", "dd"
]

ALLOWED_ATTRIBUTES = {
    "*": ["class", "id", "title"],
    "a": ["href", "target"],
    "img": ["src", "alt", "width", "height"],
    "td": ["align", "colspan", "rowspan"],
    "th": ["align", "colspan", "rowspan"],
    "iframe": ["src", "width", "height", "frameborder", "allowfullscreen"],
    "p": ["style"],
    "span": ["style"],
    "div": ["style"],
}


class MarkdownProcessor:
    def __init__(self):
        self._extensions = ["extra", "toc", "nl2br", "sane_lists", "admonition"]
        self._extension_configs = {
            "toc": {"permalink": True},
        }
        self._policy = SanitizationPolicy(
            allowed_tags=ALLOWED_TAGS,
            allowed_attributes=ALLOWED_ATTRIBUTES,
            allowed_css_properties=CSS_PRESET_TEXT,
            url_policy=UrlPolicy(
                default_handling="allow",
                default_allow_relative=True,
                allow_rules={
                    ("a", "href"): UrlRule(allowed_schemes={"http", "https", "mailto", "tel"}),
                    ("img", "src"): UrlRule(allowed_schemes={"http", "https", "data"}),
                    ("iframe", "src"): UrlRule(allowed_schemes={"http", "https"}),
                }
            )
        )

    def to_html(self, md_text):
        if not md_text:
            return ""
        html = markdown.markdown(
            md_text,
            extensions=self._extensions,
            extension_configs=self._extension_configs,
        )
        doc = JustHTML(html, fragment=True, policy=self._policy)
        return doc.to_html(pretty=False)
