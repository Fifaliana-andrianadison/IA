from pathlib import Path
import fitz  # PyMuPDF
from docx import Document


def _read_txt(file_stream):
    raw = file_stream.read()
    for encoding in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def extract_text_from_file(file_storage, filename=None):
    """Extrait le texte d'un PDF, DOCX ou TXT envoyé par le formulaire."""
    if not file_storage:
        raise ValueError("Aucun fichier reçu.")

    name = filename or file_storage.filename or ""
    extension = Path(name).suffix.lower()

    if extension == ".pdf":
        content = file_storage.read()
        if not content:
            raise ValueError("Le fichier PDF est vide.")
        try:
            with fitz.open(stream=content, filetype="pdf") as pdf:
                pages = [page.get_text("text") for page in pdf]
            text = "\n".join(pages).strip()
        except Exception as exc:
            raise ValueError("Impossible de lire ce fichier PDF.") from exc

    elif extension == ".docx":
        try:
            document = Document(file_storage)
            paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
            text = "\n".join(paragraphs).strip()
        except Exception as exc:
            raise ValueError("Impossible de lire ce fichier DOCX.") from exc

    elif extension == ".txt":
        text = _read_txt(file_storage.stream).strip()

    else:
        raise ValueError("Format non pris en charge. Utilisez PDF, DOCX ou TXT.")

    if not text:
        raise ValueError(
            "Aucun texte n'a été trouvé. Si votre PDF est un document scanné, "
            "il faudra lui appliquer une reconnaissance OCR."
        )

    return text
