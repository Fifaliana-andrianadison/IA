# ============================================================================
# services/document_reader.py
# ----------------------------------------------------------------------------
# Rôle : transformer un fichier envoyé par l'utilisateur (PDF, DOCX ou TXT)
# en une simple chaîne de texte exploitable par le modèle de résumé.
#
# Bibliothèques utilisées :
#   - PyMuPDF (importée sous le nom « pymupdf ») pour lire les PDF
#   - python-docx pour lire les fichiers Word (.docx)
#   - pathlib pour manipuler proprement l'extension du fichier
# ============================================================================

from pathlib import Path

import pymupdf  # PyMuPDF : lecture des PDF page par page (remplace l'ancien alias `fitz`, déprécié)
from docx import Document  # python-docx : lecture des fichiers Word


def _read_txt(file_stream):
    """Lit un fichier texte en essayant plusieurs encodages.

    Un fichier .txt n'indique pas toujours son encodage : on essaie donc
    les plus courants dans l'ordre (UTF-8, UTF-8 avec BOM, Windows-1252,
    Latin-1) et on garde le premier qui fonctionne.
    """
    raw = file_stream.read()

    for encoding in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue  # mauvais encodage -> on essaie le suivant

    # Dernier recours : on décode en UTF-8 en remplaçant les caractères
    # invalides, pour ne jamais planter sur un fichier exotique.
    return raw.decode("utf-8", errors="replace")


def extract_text_from_file(file_storage, filename=None):
    """Extrait le texte d'un PDF, DOCX ou TXT envoyé par le formulaire.

    file_storage : objet fichier fourni par Flask/Werkzeug
    filename     : nom déjà nettoyé (optionnel)

    Retourne le texte extrait, ou lève une ValueError explicite
    (message directement affichable à l'utilisateur) en cas de problème.
    """
    if not file_storage:
        raise ValueError("Aucun fichier reçu.")

    # On récupère le nom puis l'extension (en minuscules) du fichier.
    name = filename or file_storage.filename or ""
    extension = Path(name).suffix.lower()  # ex : ".pdf"

    # ------------------------------------------------------------------
    # Cas PDF : PyMuPDF ouvre le fichier depuis la mémoire et lit chaque page.
    # ------------------------------------------------------------------
    if extension == ".pdf":
        content = file_storage.read()
        if not content:
            raise ValueError("Le fichier PDF est vide.")

        try:
            # pymupdf.open(stream=...) lit le PDF directement depuis les octets.
            # Le « with » garantit la fermeture du document.
            with pymupdf.open(stream=content, filetype="pdf") as pdf:
                pages = [page.get_text("text") for page in pdf]
            text = "\n".join(pages).strip()
        except Exception as exc:
            # On masque le détail technique et on renvoie un message clair.
            raise ValueError("Impossible de lire ce fichier PDF.") from exc

    # ------------------------------------------------------------------
    # Cas DOCX : python-docx lit les paragraphes du document Word.
    # ------------------------------------------------------------------
    elif extension == ".docx":
        try:
            document = Document(file_storage)
            # On ignore les paragraphes vides pour un texte plus propre.
            paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
            text = "\n".join(paragraphs).strip()
        except Exception as exc:
            raise ValueError("Impossible de lire ce fichier DOCX.") from exc

    # ------------------------------------------------------------------
    # Cas TXT : lecture avec détection d'encodage.
    # ------------------------------------------------------------------
    elif extension == ".txt":
        text = _read_txt(file_storage.stream).strip()

    # ------------------------------------------------------------------
    # Tout autre format est refusé.
    # ------------------------------------------------------------------
    else:
        raise ValueError("Format non pris en charge. Utilisez PDF, DOCX ou TXT.")

    # Aucun texte trouvé : cas typique d'un PDF scanné (image sans texte).
    if not text:
        raise ValueError(
            "Aucun texte n'a été trouvé. Si votre PDF est un document scanné, "
            "il faudra lui appliquer une reconnaissance OCR."
        )

    return text
