# ============================================================================
# services/ai_summarizer.py
# ----------------------------------------------------------------------------
# Rôle : résumer un texte avec un modèle de langage Hugging Face.
#
# Étapes principales :
#   1. charger le modèle une seule fois (chargement paresseux / « lazy »)
#   2. découper le document en morceaux (chunks) adaptés au contexte du modèle
#   3. construire un « prompt » (instructions + passage à résumer)
#   4. générer le résumé de chaque morceau
#   5. nettoyer et assembler les résumés
# ============================================================================

import os

import torch                    # PyTorch : détection du GPU et calcul du modèle
from transformers import pipeline  # API haut niveau de Hugging Face

# Transformers 5 a supprimé le pipeline "summarization" : on utilise donc
# "text-generation" avec un modèle de chat. Ce modèle est public (aucune
# licence à accepter) et comprend le français.
# La variable d'environnement SUMMARIZER_MODEL permet de changer de modèle
# sans modifier le code (utile pour tester un modèle plus petit/grand).
MODEL_NAME = os.getenv("SUMMARIZER_MODEL", "Qwen/Qwen2.5-1.5B-Instruct")

# Variable globale servant de cache : None tant que le modèle n'est pas chargé.
_summarizer = None


# ============================================================================
# 1) CHARGEMENT DU MODÈLE
# ============================================================================

def load_summarizer():
    """Charge le modèle une seule fois et le conserve en mémoire.

    Charger un modèle est long (plusieurs secondes voire minutes) :
    on évite donc de le refaire à chaque requête. C'est le principe
    du cache avec la variable globale _summarizer.
    """
    global _summarizer

    if _summarizer is None:
        # device=0 utilise le GPU CUDA s'il est disponible, sinon -1 = CPU.
        device = 0 if torch.cuda.is_available() else -1

        # pipeline() télécharge le modèle au premier lancement (via Hugging Face),
        # puis le réutilise depuis le cache local.
        _summarizer = pipeline(
            task="text-generation",
            model=MODEL_NAME,
            device=device,
        )

    return _summarizer


# ============================================================================
# 2) DÉCOUPAGE DU TEXTE
# ============================================================================

def chunk_text(text, max_words=550):
    """Découpe le texte en morceaux pour éviter de dépasser le contexte du modèle.

    Un modèle de langage ne peut pas traiter un texte arbitrairement long :
    on découpe donc par groupes de 550 mots (paramètre ajustable).
    """
    words = text.split()
    return [
        " ".join(words[index:index + max_words])
        for index in range(0, len(words), max_words)
    ]


# ============================================================================
# 3) NETTOYAGE DES RÉSULTATS
# ============================================================================

def _trim_to_last_sentence(text):
    """Supprime une fin de phrase incomplète (résumé coupé en plein mot).

    Le modèle s'arrête parfois en atteignant sa limite de tokens :
    on coupe alors au dernier signe de ponctuation de fin de phrase.
    """
    stripped = text.rstrip()

    # Rien à couper si le texte est vide ou se termine déjà proprement.
    if not stripped or stripped[-1] in ".!?:":
        return stripped

    # Position du dernier point, point d'exclamation ou d'interrogation.
    last_punctuation = max(
        stripped.rfind("."),
        stripped.rfind("!"),
        stripped.rfind("?"),
    )

    if last_punctuation == -1:
        return stripped  # aucune ponctuation -> on garde tout

    return stripped[:last_punctuation + 1].strip()


def _extract_generated_text(result):
    """Extrait le texte généré de la structure renvoyée par Transformers.

    Selon la version et le modèle, la réponse peut être :
      - une liste de messages (format chat) -> on garde le dernier message "assistant"
      - une simple chaîne de caractères
    """
    generated = result[0].get("generated_text", "")

    # Avec un modèle chat, Transformers renvoie la conversation complète.
    if isinstance(generated, list):
        for message in reversed(generated):
            if message.get("role") == "assistant":
                return message.get("content", "").strip()

    if isinstance(generated, str):
        return generated.strip()

    return ""


# ============================================================================
# 4) FONCTION PRINCIPALE
# ============================================================================

def generate_summary(text, percentage=40):
    """Résume « text » en conservant environ « percentage » % de sa longueur.

    Le pourcentage est une consigne donnée au modèle : il pilote la longueur
    approximative du résumé (et donc le nombre de tokens générés).
    """
    # Validation d'entrée : on refuse un texte vide.
    if not text or not text.strip():
        raise ValueError("Le texte à résumer est vide.")

    # On borne le pourcentage entre 10 et 80 (sécurité si valeur invalide).
    try:
        percentage = max(10, min(80, int(percentage)))
    except (TypeError, ValueError):
        percentage = 40

    summarizer = load_summarizer()
    chunks = chunk_text(text)
    summaries = []

    # On résume chaque morceau séparément (en gardant l'ordre).
    for index, chunk in enumerate(chunks, start=1):
        # Longueur maximale de sortie : proportionnelle à la taille du passage.
        # Le facteur 3 laisse de la marge car un résumé peut être plus verbeux
        # qu'un simple ratio mot-pour-mot. Plafonné à 700 tokens.
        approximate_words = max(80, int(len(chunk.split()) * percentage / 100 * 3))
        max_new_tokens = min(700, approximate_words)

        # Le premier passage porte le titre général ; les suivants
        # commencent directement par une section.
        title_instruction = (
            "commence par le titre '# Résumé du document – SmartSummarizer AI', "
            if index == 1
            else "ne mets aucun titre, commence directement par une section "
        )

        # --- Prompt au format « chat » : un message système + un message utilisateur ---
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

        # --- Génération ---
        result = summarizer(
            messages,
            max_new_tokens=max_new_tokens,  # limite de longueur de la réponse
            do_sample=False,               # génération déterministe (pas d'aléatoire)
            return_full_text=False,        # ne renvoie que le texte généré
        )

        summary_part = _extract_generated_text(result)
        if not summary_part:
            raise RuntimeError(
                f"Le modèle n'a pas produit de résumé pour le passage {index}."
            )

        # Coupe une éventuelle phrase inachevée.
        summary_part = _trim_to_last_sentence(summary_part) or summary_part
        summaries.append(summary_part)

    # Assemble les résumés des différents passages en un seul document.
    return "\n\n".join(summaries).strip()
