from html import escape, unescape
from re import compile as pattern

from markdown_it import MarkdownIt
from markdown_it.tree import SyntaxTreeNode


class TelegramMarkdown:
    """Adapt CommonMark to the HTML supported by Telegram messages."""

    parser = (
        MarkdownIt("commonmark", {"html": False, "maxNesting": 16})
        .enable("strikethrough")
        .enable("table")
    )
    html_tags = pattern(r"<[^>]+>")
    custom_emoji_url = pattern(r"tg://emoji\?id=([1-9][0-9]{0,19})")
    styles = {"strong": "b", "em": "i", "s": "s"}
    table_cells = {"th", "td"}

    def __init__(self, *, rich: bool, custom_emoji: bool) -> None:
        self.rich = rich
        self.custom_emoji = custom_emoji

    @classmethod
    def render(
        cls, source: str, limit: int, *, custom_emoji: bool = False
    ) -> str:
        """Render Markdown as Telegram HTML.

        Args:
            source: The saved CommonMark message.
            limit: Available characters after the surrounding menu text.
        Returns:
            Formatted HTML, or escaped text if the formatted body is too long.
        """
        document = SyntaxTreeNode(cls.parser.parse(source))
        result = cls(rich=False, custom_emoji=custom_emoji)._blocks(document)
        text = unescape(cls.html_tags.sub("", result))
        if len(text) > limit:
            result = escape(text[:limit])
        return result

    @classmethod
    def rich_table(cls, source: str) -> str | None:
        document = SyntaxTreeNode(cls.parser.parse(source))
        result = None
        if any(node.type == "table" for node in document.walk()):
            result = cls(rich=True, custom_emoji=True)._blocks(document)
        return result

    def _blocks(self, node: SyntaxTreeNode, *, quoted: bool = False) -> str:
        parts = (self._block(child, quoted=quoted) for child in node.children)
        return "\n\n".join(part for part in parts if part)

    def _block(self, node: SyntaxTreeNode, *, quoted: bool) -> str:
        match node.type:
            case "paragraph":
                body = self._inlines(node)
                result = f"<p>{body}</p>" if self.rich else body
            case "heading":
                body = self._inlines(node, styled=True)
                result = f"<h2>{body}</h2>" if self.rich else f"<b>{body}</b>"
            case "table" if self.rich:
                body = self._blocks(node)
                result = f"<table bordered striped compact>{body}</table>"
            case "thead" | "tbody" if self.rich:
                result = self._blocks(node)
            case "tr" if self.rich:
                result = f"<tr>{self._blocks(node)}</tr>"
            case tag if self.rich and tag in self.table_cells:
                result = f"<{tag}>{self._inlines(node)}</{tag}>"
            case "table":
                rows = []
                for group in node.children:
                    if group.type != "tbody":
                        continue
                    for row in group.children:
                        cells = [self._inlines(cell) for cell in row.children]
                        if cells:
                            title = cells[0]
                            if not title.startswith("<b>"):
                                title = f"<b>{title}</b>"
                            rows.append(" · ".join((title, *cells[1:])))
                result = "\n".join(rows)
            case "blockquote":
                content = self._blocks(node, quoted=True)
                result = (
                    content
                    if quoted
                    else f"<blockquote>{content}</blockquote>"
                )
            case "ordered_list" | "bullet_list":
                start = int(node.attrs.get("start", 1))
                lines = []
                for number, item in enumerate(node.children, start):
                    marker = (
                        f"{number}." if node.type == "ordered_list" else "•"
                    )
                    lines.append(
                        f"{marker} {self._blocks(item, quoted=quoted)}"
                    )
                result = "\n".join(lines)
            case "fence" | "code_block":
                code = escape(node.content.removesuffix("\n"))
                result = code if quoted else f"<pre>{code}</pre>"
            case "hr":
                result = "────"
            case _:
                result = self._blocks(node, quoted=quoted)
        return result

    def _inlines(self, node: SyntaxTreeNode, *, styled: bool = False) -> str:
        return "".join(
            self._inline(child, styled=styled) for child in node.children
        )

    def _inline(self, node: SyntaxTreeNode, *, styled: bool) -> str:
        tag = self.styles.get(node.type)
        if tag:
            result = f"<{tag}>{self._inlines(node, styled=True)}</{tag}>"
        elif node.type == "link":
            url = str(node.attrs.get("href", ""))
            label = self._inlines(node, styled=True)
            result = label
            if url.lower().startswith(("https://", "http://")):
                result = f'<a href="{escape(url, quote=True)}">{label}</a>'
        elif node.type == "image":
            result = escape(node.content)
            match = self.custom_emoji_url.fullmatch(
                str(node.attrs.get("src", ""))
            )
            if self.custom_emoji and match and 0 < len(node.content) <= 16:
                result = f'<tg-emoji emoji-id="{match[1]}">{result}</tg-emoji>'
        elif node.type in {"softbreak", "hardbreak"}:
            result = "\n"
        elif node.type == "code_inline" and not styled:
            result = f"<code>{escape(node.content)}</code>"
        elif node.children:
            result = self._inlines(node, styled=styled)
        else:
            result = escape(node.content)
        return result
