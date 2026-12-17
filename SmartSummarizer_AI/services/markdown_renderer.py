# ============================================================================
# services/markdown_renderer.py
# ----------------------------------------------------------------------------
# Rôle : deux utilitaires autour du Markdown généré par l'IA.
#
#   1. render_markdown_to_html : Markdown -> HTML (affichage formaté)
#   2. strip_markdown_for_speech : Markdown -> texte brut (pour la voix)
#
# Un « mini-parseur » maison est utilisé plutôt qu'une bibliothèque externe :
# il suffit pour le sous-ensemble de Markdown produit par notre prompt
# (titres #, listes -, 1., gras, italique, code inline, blocs de code).
# ============================================================================

import html  # pour échapper les caractères dangereux (<, >, &...)
import re    # expressions régulières

# --- Motifs (regex) compilés une seule fois pour plus d'efficacité --------
_HEADING_RE = re.compile(r"^(#{1,3})\s+(.*)$")      # "# Titre", "## Titre"...
_BULLET_RE = re.compile(r"^[-*•]\s+(.*)$")          # "- élément"
_NUMBERED_RE = re.compile(r"^\d+[.)]\s+(.*)$")      # "1. élément"
_CODE_SPAN_RE = re.compile(r"`([^`]+)`")            # `code`
_BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")           # **gras**
_ITALIC_RE = re.compile(r"\*([^*]+)\*")             # *italique*


# ============================================================================
# 1) OUTILS INTERNES
# ============================================================================

def _inline(text):
    """Échappe le HTML puis applique gras, italique et code inline.

    L'ordre est important : on échappe D'ABORD le HTML brut, sinon un
    « <script> » présent dans le texte du document serait injecté dans la page.
    """
    escaped = html.escape(text)
    escaped = _CODE_SPAN_RE.sub(r"<code>\1</code>", escaped)
    escaped = _BOLD_RE.sub(r"<strong>\1</strong>", escaped)
    escaped = _ITALIC_RE.sub(r"<em>\1</em>", escaped)
    return escaped


# ============================================================================
# 2) MARKDOWN -> HTML
# ============================================================================

def render_markdown_to_html(text):
    """Convertit le résumé Markdown en HTML structuré (titre, sections,
    listes à puces/numérotées, blocs de code) façon document formaté."""
    if not text or not text.strip():
        return ""

    lines = text.splitlines()
    parts = []  # morceaux de HTML accumulés

    # Si le résumé n'a pas déjà un titre de niveau 1, on en ajoute un.
    if not any(_HEADING_RE.match(line.strip()) and line.strip().startswith("# ")
               for line in lines):
        parts.append('<h1 class="summary-title">Résumé – SmartSummarizer AI</h1>')

    # État du parseur : type de liste ouverte ("ul"/"ol") et paragraphe en cours.
    list_type = None
    paragraph = []

    def close_paragraph():
        """Ferme le paragraphe en cours en le transformant en <p>."""
        if paragraph:
            parts.append(f"<p>{_inline(' '.join(paragraph))}</p>")
            paragraph.clear()

    def close_list():
        """Ferme la liste ouverte (<ul> ou <ol>)."""
        nonlocal list_type
        if list_type:
            parts.append(f"</{list_type}>")
            list_type = None

    def open_list(new_type):
        """Ouvre une liste du bon type, en fermant l'ancienne si nécessaire."""
        nonlocal list_type
        if list_type != new_type:
            close_list()
            parts.append(f"<{new_type}>")
            list_type = new_type

    # --- Parcours ligne par ligne ---
    index = 0
    while index < len(lines):
        stripped = lines[index].strip()

        # --- Bloc de code clôturé : ```langage ... ``` ---
        if stripped.startswith("```"):
            close_paragraph()
            close_list()
            # Langage indiqué après les trois backticks (nettoyé), "texte" par défaut.
            language = stripped[3:].strip() or "texte"
            language = re.sub(r"[^A-Za-z0-9_+-]", "", language) or "texte"
            index += 1
            code_lines = []
            # On accumule jusqu'à la ligne de fermeture ```.
            while index < len(lines) and not lines[index].strip().startswith("```"):
                code_lines.append(lines[index])
                index += 1
            index += 1  # saute la ligne de fermeture éventuelle
            # html.escape : le code est affiché, pas exécuté.
            code_html = html.escape("\n".join(code_lines))
            parts.append(
                '<div class="code-block">'
                f'<div class="code-header"><span>{html.escape(language)}</span>'
                '<button type="button" class="code-copy-btn"><svg class="icon icon-xs"><use href="#i-copy"/></svg> <span class="code-copy-label">Copier</span></button></div>'
                f"<pre><code>{code_html}</code></pre></div>"
            )
            continue

        # --- Ligne vide : sépare les blocs ---
        if not stripped:
            close_paragraph()
            close_list()
            index += 1
            continue

        # --- Titre (#, ##, ###) ---
        heading = _HEADING_RE.match(stripped)
        if heading:
            close_paragraph()
            close_list()
            level = len(heading.group(1))  # nombre de #
            css_class = ' class="summary-title"' if level == 1 else ""
            parts.append(f"<h{level}{css_class}>{_inline(heading.group(2).strip())}</h{level}>")
            index += 1
            continue

        # --- Élément de liste à puces ---
        bullet = _BULLET_RE.match(stripped)
        if bullet:
            close_paragraph()
            open_list("ul")
            parts.append(f"<li>{_inline(bullet.group(1).strip())}</li>")
            index += 1
            continue

        # --- Élément de liste numérotée ---
        numbered = _NUMBERED_RE.match(stripped)
        if numbered:
            close_paragraph()
            open_list("ol")
            parts.append(f"<li>{_inline(numbered.group(1).strip())}</li>")
            index += 1
            continue

        # --- Sinon : ligne de texte normale -> paragraphe ---
        close_list()
        paragraph.append(stripped)
        index += 1

    # Ferme ce qui restait ouvert à la fin du texte.
    close_paragraph()
    close_list()
    return "\n".join(parts)


# ============================================================================
# 3) MARKDOWN -> TEXTE BRUT (POUR LA SYNTHÈSE VOCALE)
# ============================================================================

def strip_markdown_for_speech(text):
    """Retire la syntaxe Markdown pour que la synthèse vocale ne lise
    pas les symboles (#, *, `, puces...) à voix haute."""
    if not text or not text.strip():
        return ""

    cleaned_lines = []
    for line in text.splitlines():
        stripped = line.strip()

        # Ignore les délimiteurs de blocs de code (```).
        if stripped.startswith("```"):
            continue

        # Retire les préfixes Markdown en début de ligne.
        stripped = re.sub(r"^#{1,3}\s+", "", stripped)   # titres
        stripped = re.sub(r"^>\s?", "", stripped)        # citations
        stripped = re.sub(r"^[-*•]\s+", "", stripped)    # puces
        stripped = re.sub(r"^\d+[.)]\s+", "", stripped)  # listes numérotées
        cleaned_lines.append(stripped)

    cleaned = "\n".join(cleaned_lines)

    # Liens [texte](url) -> on garde seulement le texte.
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", cleaned)
    # Retire les symboles d'emphase et de code.
    cleaned = cleaned.replace("**", "").replace("*", "").replace("`", "")
    # Normalise les espaces et les lignes vides multiples.
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()
