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
from transformers import AutoTokenizer, pipeline  # API haut niveau de Hugging Face

# Transformers 5 a supprimé le pipeline "summarization" : on utilise donc
# "text-generation" avec un modèle de chat. Ce modèle est public (aucune
# licence à accepter) et comprend le français.
# La variable d'environnement SUMMARIZER_MODEL permet de changer de modèle
# sans modifier le code (utile pour tester un modèle plus petit/grand).
MODEL_NAME = os.getenv("SUMMARIZER_MODEL", "Qwen/Qwen2.5-1.5B-Instruct")

# --- Fournisseur d'inférence -------------------------------------------------
# "auto"  : utilise Groq si GROQ_API_KEY est définie, sinon le modèle local.
# "groq"  : force l'API Groq (cloud, rapide, aucun modèle à télécharger).
# "local" : force Transformers en local (CPU/GPU), même si une clé est présente.
PROVIDER = os.getenv("SUMMARIZER_PROVIDER", "auto").strip().lower()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

# Modèle de chat de secours (format Qwen / ChatML). Certains caches ne
# contiennent que les poids du modèle et `config.json` : le tokenizer est
# alors reconstruit à vide, sans `chat_template`, et le pipeline plante avec
# « Cannot use chat template functions because tokenizer.chat_template is not
# set » (voir la doc https://huggingface.co/docs/transformers/main/en/chat_templating).
# On attache ce gabarit si le tokenizer chargé n'en a pas.
FALLBACK_CHAT_TEMPLATE = (
    "{% for message in messages %}"
    "{% if message['role'] == 'system' %}"
    "<|im_start|>system\n{{ message['content'] }}<|im_end|>\n"
    "{% elif message['role'] == 'user' %}"
    "<|im_start|>user\n{{ message['content'] }}<|im_end|>\n"
    "{% elif message['role'] == 'assistant' %}"
    "<|im_start|>assistant\n{{ message['content'] }}<|im_end|>\n"
    "{% endif %}"
    "{% endfor %}"
    "{% if add_generation_prompt %}<|im_start|>assistant\n{% endif %}"
)

# --- Budget de génération (important sans GPU) -----------------------------
# Sur CPU, le modèle génère les tokens un par un : le temps est presque
# proportionnel au nombre total de tokens produits. Ces trois valeurs sont
# lisibles dans le .env pour être ajustées sans toucher au code.
#   SUMMARIZER_CHUNK_WORDS     : mots par passage envoyé au modèle
#   SUMMARIZER_MAX_NEW_TOKENS : plafond de tokens générés par passage
#   SUMMARIZER_MAX_WORDS      : nombre maximal de mots du document traité
CHUNK_WORDS = int(os.getenv("SUMMARIZER_CHUNK_WORDS", "550"))
MAX_NEW_TOKENS = int(os.getenv("SUMMARIZER_MAX_NEW_TOKENS", "220"))
MAX_DOCUMENT_WORDS = int(os.getenv("SUMMARIZER_MAX_WORDS", "6000"))

# Variables globales servant de cache : None tant que rien n'est chargé.
_summarizer = None
_groq_client = None


def use_groq():
    """Dit si on résume via l'API Groq plutôt qu'avec le modèle local.

    En mode "auto", la simple présence de GROQ_API_KEY active Groq : c'est le
    moyen le plus simple de passer au cloud sans modifier le reste du code.
    """
    if PROVIDER == "groq":
        if not GROQ_API_KEY:
            raise RuntimeError(
                "SUMMARIZER_PROVIDER=groq mais GROQ_API_KEY est vide. "
                "Ajoutez votre clé dans le fichier .env."
            )
        return True
    if PROVIDER == "local":
        return False
    return bool(GROQ_API_KEY)


def _get_groq_client():
    """Crée (une seule fois) le client Groq."""
    global _groq_client

    if _groq_client is None:
        if not GROQ_API_KEY:
            raise RuntimeError("GROQ_API_KEY est vide : impossible d'utiliser Groq.")
        try:
            from groq import Groq
        except ImportError as exc:
            raise RuntimeError(
                "Le paquet 'groq' est requis : pip install groq"
            ) from exc
        _groq_client = Groq(api_key=GROQ_API_KEY)

    return _groq_client


def _generate_with_groq(messages, max_new_tokens):
    """Envoie un chat à Groq et renvoie le texte de l'assistant."""
    response = _get_groq_client().chat.completions.create(
        model=GROQ_MODEL,
        messages=messages,
        temperature=0,                       # génération déterministe
        max_completion_tokens=max_new_tokens,
    )
    return (response.choices[0].message.content or "").strip()


# ============================================================================
# 1) CHARGEMENT DU MODÈLE LOCAL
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

        # On charge le tokenizer explicitement : pipeline() le ferait aussi,
        # mais on a ainsi l'occasion de vérifier qu'il est complet et qu'il
        # possède un gabarit de chat (nécessaire pour passer des messages).
        tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

        if tokenizer.vocab_size <= 1:
            # Cache incomplet : sans tokenizer.json / tokenizer_config.json /
            # vocab.json / merges.txt, Transformers fabrique un tokenizer vide.
            raise RuntimeError(
                "Le tokenizer de « " + MODEL_NAME + " » est incomplet dans le "
                "cache local (vocabulaire vide). Téléchargez ses fichiers avec : "
                "python -c \"from huggingface_hub import snapshot_download; "
                "snapshot_download('" + MODEL_NAME + "')\""
            )

        if not tokenizer.chat_template:
            tokenizer.chat_template = FALLBACK_CHAT_TEMPLATE

        # pipeline() télécharge le modèle au premier lancement (via Hugging Face),
        # puis le réutilise depuis le cache local. On lui passe le tokenizer
        # vérifié plutôt que de lui laisser en charger un autre.
        _summarizer = pipeline(
            task="text-generation",
            model=MODEL_NAME,
            tokenizer=tokenizer,
            device=device,
        )

    return _summarizer


# ============================================================================
# 2) DÉCOUPAGE DU TEXTE
# ============================================================================

def chunk_text(text, max_words=CHUNK_WORDS):
    """Découpe le texte en morceaux pour éviter de dépasser le contexte du modèle.

    Un modèle de langage ne peut pas traiter un texte arbitrairement long :
    on découpe donc par groupes de CHUNK_WORDS mots (550 par défaut,
    configurable via SUMMARIZER_CHUNK_WORDS).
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


def _build_messages(chunk, index, percentage):
    """Construit le prompt « chat » commun aux deux fournisseurs (Groq et local)."""
    title_instruction = (
        "commence par le titre '# Résumé du document – SmartSummarizer AI', "
        if index == 1
        else "ne mets aucun titre, commence directement par une section "
    )

    return [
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

    # Garde-fou : sur CPU, un document très long demanderait des dizaines de
    # minutes et risquerait de faire expirer la requête HTTP. On limite donc
    # la quantité de texte traitée et on prévient l'utilisateur dans le résumé.
    words = text.split()
    truncated = len(words) > MAX_DOCUMENT_WORDS
    if truncated:
        text = " ".join(words[:MAX_DOCUMENT_WORDS])

    # Un seul charger : Groq n'a aucun modèle local à télécharger.
    groq_mode = use_groq()
    summarizer = None if groq_mode else load_summarizer()
    chunks = chunk_text(text)
    summaries = []

    # On résume chaque morceau séparément (en gardant l'ordre).
    for index, chunk in enumerate(chunks, start=1):
        # Longueur maximale de sortie : proportionnelle à la taille du passage.
        # Anciennement : facteur 3 et plafond 700 tokens, ce qui revenait à
        # générer jusqu'à 13 000 tokens pour un long PDF (~23 min sur CPU).
        # On passe à un facteur 1 et un plafond de MAX_NEW_TOKENS (220) :
        # le travail de décodage est réduit d'environ 3 à 5 fois.
        approximate_words = max(60, int(len(chunk.split()) * percentage / 100))
        max_new_tokens = min(MAX_NEW_TOKENS, approximate_words)

        # Prompt commun aux deux fournisseurs.
        messages = _build_messages(chunk, index, percentage)

        # --- Génération : API Groq (cloud) ou modèle local (Transformers) ---
        if groq_mode:
            summary_part = _generate_with_groq(messages, max_new_tokens)
        else:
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
    result = "\n\n".join(summaries).strip()

    # Si le document a été tronqué, on l'indique clairement dans le résultat
    # plutôt que de laisser croire que tout le fichier a été analysé.
    if truncated:
        result = (
            f"> ⚠️ Document trop long : seuls les {MAX_DOCUMENT_WORDS} premiers "
            "mots ont été résumés (limite fixée pour éviter les timeouts et "
            "maîtriser la taille des requêtes).\n\n"
            + result
        )

    return result
