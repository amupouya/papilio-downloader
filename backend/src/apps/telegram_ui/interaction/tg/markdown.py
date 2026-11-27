from html import escape, unescape
from re import compile as pattern

from markdown_it import MarkdownIt
from markdown_it.tree import SyntaxTreeNode


class TelegramMarkdown:
    """Adapt CommonMark to the HTML supported by Telegram messages."""

    parser = (
        MarkdownIt("commonmark", {"html": False, "maxNesting": 16})
        .enable("strikethrough")
        .disable("image")
    )
    html_tags = pattern(r"<[^>]+>")
    styles = {"strong": "b", "em": "i", "s": "s"}

    @classmethod
    def render(cls, source: str, limit: int) -> str:
        """Render Markdown as Telegram HTML.

        Args:
            source: The saved CommonMark message.
            limit: Available characters after the surrounding menu text.
        Returns:
            Formatted HTML, or escaped text if the formatted body is too long.
        """
        document = SyntaxTreeNode(cls.parser.parse(source))
        result = cls._blocks(document)
        text = unescape(cls.html_tags.sub("", result))
        if len(text) > limit:
            result = escape(text[:limit])
        return result

    @classmethod
    def _blocks(cls, node: SyntaxTreeNode, *, quoted: bool = False) -> str:
        parts = (cls._block(child, quoted=quoted) for child in node.children)
        return "\n\n".join(part for part in parts if part)

    @classmethod
    def _block(cls, node: SyntaxTreeNode, *, quoted: bool) -> str:
        match node.type:
            case "paragraph":
                result = cls._inlines(node)
            case "heading":
                result = f"<b>{cls._inlines(node, styled=True)}</b>"
            case "blockquote":
                content = cls._blocks(node, quoted=True)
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
                        f"{marker} {cls._blocks(item, quoted=quoted)}"
                    )
                result = "\n".join(lines)
            case "fence" | "code_block":
                code = escape(node.content.removesuffix("\n"))
                result = code if quoted else f"<pre>{code}</pre>"
            case "hr":
                result = "────"
            case _:
                result = cls._blocks(node, quoted=quoted)
        return result

    @classmethod
    def _inlines(cls, node: SyntaxTreeNode, *, styled: bool = False) -> str:
        return "".join(
            cls._inline(child, styled=styled) for child in node.children
        )

    @classmethod
    def _inline(cls, node: SyntaxTreeNode, *, styled: bool) -> str:
        tag = cls.styles.get(node.type)
        if tag:
            result = f"<{tag}>{cls._inlines(node, styled=True)}</{tag}>"
        elif node.type == "link":
            url = str(node.attrs.get("href", ""))
            label = cls._inlines(node, styled=True)
            result = label
            if url.lower().startswith(("https://", "http://")):
                result = f'<a href="{escape(url, quote=True)}">{label}</a>'
        elif node.type in {"softbreak", "hardbreak"}:
            result = "\n"
        elif node.type == "code_inline" and not styled:
            result = f"<code>{escape(node.content)}</code>"
        elif node.children:
            result = cls._inlines(node, styled=styled)
        else:
            result = escape(node.content)
        return result
