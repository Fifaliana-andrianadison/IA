# ============================================================================
# services/__init__.py
# ----------------------------------------------------------------------------
# Ce fichier (même vide) indique à Python que le dossier « services » est un
# package importable : c'est ce qui permet d'écrire
#     from services.ai_summarizer import generate_summary
# depuis app.py.
#
# Chaque module du dossier a une responsabilité unique :
#   - document_reader.py  : PDF/DOCX/TXT -> texte
#   - ai_summarizer.py    : texte -> résumé (modèle de langage)
#   - speech_service.py   : texte -> audio WAV (voix française)
#   - markdown_renderer.py: Markdown -> HTML / texte brut
# ============================================================================
