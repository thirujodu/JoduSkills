from html.parser import HTMLParser
from urllib.parse import urlparse


ALLOWED_TAGS = {
    "p", "br", "strong", "em", "u", "s", "ul", "ol", "li",
    "a", "code", "pre", "blockquote", "h2", "h3", "h4",
}
ALLOWED_ATTRIBUTES = {
    "a": {"href", "title", "target", "rel"},
}


class _Sanitizer(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.output = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag not in ALLOWED_TAGS:
            return
        attributes = []
        for name, value in attrs:
            name = name.lower()
            if name not in ALLOWED_ATTRIBUTES.get(tag, set()) or not value:
                continue
            if name == "href":
                parsed = urlparse(value)
                if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                    continue
            if name == "target" and value != "_blank":
                continue
            if name == "rel":
                value = "noopener noreferrer"
            attributes.append(f' {name}="{self.escape(value)}"')
        self.output.append(f"<{tag}{''.join(attributes)}>")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag.lower() in ALLOWED_TAGS and tag.lower() != "br":
            self.output.append(f"</{tag.lower()}>")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in ALLOWED_TAGS:
            self.output.append(f"</{tag}>")

    def handle_data(self, data):
        self.output.append(self.escape(data))

    @staticmethod
    def escape(value):
        return (
            value.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
            .replace("'", "&#x27;")
        )


def sanitize_rich_text(value):
    parser = _Sanitizer()
    parser.feed(value or "")
    parser.close()
    return "".join(parser.output)
