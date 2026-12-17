import html
import re

_HEADING_RE = re.compile(r"^(#{1,3})\s+(.*)$")
_BULLET_RE = re.compile(r"^[-*•]\s+(.*)$")
_NUMBERED_RE = re.compile(r"^\d+[.)]\s+(.*)$")
_CODE_SPAN_RE = re.compile(r"`([^`]+)`")
_BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")
_ITALIC_RE = re.compile(r"\*([^*]+)\*")


def _inline(text):
    """Échappe le HTML puis applique gras, italique et code inline."""
    escaped = html.escape(text)
    escaped = _CODE_SPAN_RE.sub(r"<code>\1</code>", escaped)
    escaped = _BOLD_RE.sub(r"<strong>\1</strong>", escaped)
    escaped = _ITALIC_RE.sub(r"<em>\1</em>", escaped)
    return escaped


def render_markdown_to_html(text):
    """Convertit le résumé Markdown en HTML structuré (titre, sections,
    listes à puces/numérotées, blocs de code) façon document formaté."""
    if not text or not text.strip():
        return ""

    lines = text.splitlines()
    parts = []

    if not any(_HEADING_RE.match(line.strip()) and line.strip().startswith("# ")
               for line in lines):
        parts.append('<h1 class="summary-title">Résumé – SmartSummarizer AI</h1>')

    list_type = None
    paragraph = []

    def close_paragraph():
        if paragraph:
            parts.append(f"<p>{_inline(' '.join(paragraph))}</p>")
            paragraph.clear()

    def close_list():
        nonlocal list_type
        if list_type:
            parts.append(f"</{list_type}>")
            list_type = None

    def open_list(new_type):
        nonlocal list_type
        if list_type != new_type:
            close_list()
            parts.append(f"<{new_type}>")
            list_type = new_type

    index = 0
    while index < len(lines):
        stripped = lines[index].strip()

        # Bloc de code clôturé : ```langage
        if stripped.startswith("```"):
            close_paragraph()
            close_list()
            language = stripped[3:].strip() or "texte"
            language = re.sub(r"[^A-Za-z0-9_+-]", "", language) or "texte"
            index += 1
            code_lines = []
            while index < len(lines) and not lines[index].strip().startswith("```"):
                code_lines.append(lines[index])
                index += 1
            index += 1  # saute la ligne de fermeture éventuelle
            code_html = html.escape("\n".join(code_lines))
            parts.append(
                '<div class="code-block">'
                f'<div class="code-header"><span>{html.escape(language)}</span>'
                '<button type="button" class="code-copy-btn"><svg class="icon icon-xs"><use href="#i-copy"/></svg> <span class="code-copy-label">Copier</span></button></div>'
                f"<pre><code>{code_html}</code></pre></div>"
            )
            continue

        if not stripped:
            close_paragraph()
            close_list()
            index += 1
            continue

        heading = _HEADING_RE.match(stripped)
        if heading:
            close_paragraph()
            close_list()
            level = len(heading.group(1))
            css_class = ' class="summary-title"' if level == 1 else ""
            parts.append(f"<h{level}{css_class}>{_inline(heading.group(2).strip())}</h{level}>")
            index += 1
            continue

        bullet = _BULLET_RE.match(stripped)
        if bullet:
            close_paragraph()
            open_list("ul")
            parts.append(f"<li>{_inline(bullet.group(1).strip())}</li>")
            index += 1
            continue

        numbered = _NUMBERED_RE.match(stripped)
        if numbered:
            close_paragraph()
            open_list("ol")
            parts.append(f"<li>{_inline(numbered.group(1).strip())}</li>")
            index += 1
            continue

        close_list()
        paragraph.append(stripped)
        index += 1

    close_paragraph()
    close_list()
    return "\n".join(parts)


def strip_markdown_for_speech(text):
    """Retire la syntaxe Markdown pour que la synthèse vocale ne lise
    pas les symboles (#, *, `, puces...) à voix haute."""
    if not text or not text.strip():
        return ""

    cleaned_lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            continue
        stripped = re.sub(r"^#{1,3}\s+", "", stripped)
        stripped = re.sub(r"^>\s?", "", stripped)
        stripped = re.sub(r"^[-*•]\s+", "", stripped)
        stripped = re.sub(r"^\d+[.)]\s+", "", stripped)
        cleaned_lines.append(stripped)

    cleaned = "\n".join(cleaned_lines)
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", cleaned)
    cleaned = cleaned.replace("**", "").replace("*", "").replace("`", "")
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()
