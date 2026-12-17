import os

import torch
from transformers import pipeline

# Transformers 5 a supprimé le pipeline "summarization" : on utilise donc
# "text-generation" avec un modèle de chat. Ce modèle est public (aucune
# licence à accepter) et comprend le français.
MODEL_NAME = os.getenv("SUMMARIZER_MODEL", "Qwen/Qwen2.5-1.5B-Instruct")

_summarizer = None


def load_summarizer():
    """Charge le modèle une seule fois et le conserve en mémoire."""
    global _summarizer

    if _summarizer is None:
        device = 0 if torch.cuda.is_available() else -1

        _summarizer = pipeline(
            task="text-generation",
            model=MODEL_NAME,
            device=device,
        )

    return _summarizer


def chunk_text(text, max_words=550):
    """Découpe le texte en morceaux pour éviter de dépasser le contexte du modèle."""
    words = text.split()
    return [
        " ".join(words[index:index + max_words])
        for index in range(0, len(words), max_words)
    ]


def _trim_to_last_sentence(text):
    """Supprime une fin de phrase incomplète (résumé coupé en plein mot)."""
    stripped = text.rstrip()

    if not stripped or stripped[-1] in ".!?:":
        return stripped

    last_punctuation = max(
        stripped.rfind("."),
        stripped.rfind("!"),
        stripped.rfind("?"),
    )

    if last_punctuation == -1:
        return stripped

    return stripped[:last_punctuation + 1].strip()


def _extract_generated_text(result):
    generated = result[0].get("generated_text", "")

    # Avec un modèle chat, Transformers renvoie la conversation complète.
    if isinstance(generated, list):
        for message in reversed(generated):
            if message.get("role") == "assistant":
                return message.get("content", "").strip()

    if isinstance(generated, str):
        return generated.strip()

    return ""


def generate_summary(text, percentage=40):
    if not text or not text.strip():
        raise ValueError("Le texte à résumer est vide.")

    try:
        percentage = max(10, min(80, int(percentage)))
    except (TypeError, ValueError):
        percentage = 40

    summarizer = load_summarizer()
    chunks = chunk_text(text)
    summaries = []

    for index, chunk in enumerate(chunks, start=1):
        approximate_words = max(80, int(len(chunk.split()) * percentage / 100 * 3))
        max_new_tokens = min(700, approximate_words)

        title_instruction = (
            "commence par le titre '# Résumé du document – SmartSummarizer AI', "
            if index == 1
            else "ne mets aucun titre, commence directement par une section "
        )

        messages = [
            {
                "role": "system",
                "content": (
                    "Tu es un assistant professionnel spécialisé dans la synthèse "
                    "de documents. Réponds exclusivement en français. "
                    "Respecte fidèlement le texte source. N'invente aucun fait, "
                    "chiffre, nom, date ou conclusion. Supprime les répétitions "
                    "et conserve les informations essentielles."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Résume le passage ci-dessous en conservant environ "
                    f"{percentage}% de sa longueur initiale. "
                    "Formate le résultat en Markdown structuré : "
                    f"{title_instruction}"
                    "découpe en sections numérotées avec '## 1. Titre', "
                    "'## 2. Titre', etc. Utilise des listes à puces "
                    "(- ...) pour les énumérations. Si le passage contient "
                    "des commandes ou du code, place-les dans un bloc "
                    "```powershell ou ```bash. Sinon, utilise des paragraphes "
                    "clairs. Ne donne pas de commentaire sur ta méthode.\n\n"
                    f"PASSAGE :\n{chunk}"
                ),
            },
        ]

        result = summarizer(
            messages,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            return_full_text=False,
        )

        summary_part = _extract_generated_text(result)
        if not summary_part:
            raise RuntimeError(
                f"Le modèle n'a pas produit de résumé pour le passage {index}."
            )

        summary_part = _trim_to_last_sentence(summary_part) or summary_part
        summaries.append(summary_part)

    return "\n\n".join(summaries).strip()
