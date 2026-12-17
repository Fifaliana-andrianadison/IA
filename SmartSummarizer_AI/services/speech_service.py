# ============================================================================
# services/speech_service.py
# ----------------------------------------------------------------------------
# Rôle : transformer un texte français en audio (synthèse vocale, « TTS »).
#
# Modèle utilisé : facebook/mms-tts-fra (Meta) de type VITS.
#   - VITS est un modèle « end-to-end » : texte -> forme d'onde audio.
#   - Il est exécuté localement avec PyTorch + Transformers.
#
# Sortie : un buffer mémoire contenant un fichier WAV (PCM 16 bits).
# ============================================================================

import io

import re
import numpy as np          # calcul sur les tableaux audio
import torch               # modèle PyTorch
from scipy.io import wavfile  # écriture du fichier WAV
from transformers import AutoTokenizer, VitsModel

# Nom du modèle de voix française sur Hugging Face.
MODEL_NAME = "facebook/mms-tts-fra"

# Cache global : le modèle n'est chargé qu'une seule fois.
_tokenizer = None
_model = None


# ============================================================================
# 1) CHARGEMENT DU MODÈLE
# ============================================================================

def load_tts():
    """Charge le modèle de synthèse vocale française une seule fois.

    Comme pour le résumé, on garde le modèle en mémoire pour ne pas
    payer le coût du chargement à chaque requête.
    """
    global _tokenizer, _model

    if _tokenizer is None or _model is None:
        # Le tokenizer transforme le texte en identifiants numériques.
        _tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
        # Le modèle VITS produit la forme d'onde audio à partir de ces identifiants.
        _model = VitsModel.from_pretrained(MODEL_NAME)
        # eval() désactive le mode entraînement (dropout...) : sortie stable.
        _model.eval()

    return _tokenizer, _model


# ============================================================================
# 2) DÉCOUPAGE DU TEXTE
# ============================================================================

def split_sentences(text, max_chars=250):
    """Découpe le texte en segments courts, de préférence à une limite de mot.

    Pourquoi ? Un long texte généré d'un coup peut saturer le modèle et
    produire un audio de mauvaise qualité. On découpe donc :
      1. d'abord en phrases (après . ! ?),
      2. puis en morceaux d'au plus « max_chars » caractères,
         sans couper les mots en deux.
    """
    # split avec « lookbehind » : on coupe APRÈS la ponctuation,
    # sans la supprimer (le lookbehind ne consomme pas le séparateur).
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    chunks = []
    current = ""

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        words = sentence.split()
        piece = ""

        # On remplit « piece » mot par mot tant que la longueur maximale le permet.
        for word in words:
            candidate = f"{piece} {word}".strip()
            if len(candidate) <= max_chars:
                piece = candidate
            else:
                if piece:
                    # Le morceau précédent est complet : on l'ajoute.
                    if current:
                        chunks.append(current)
                        current = ""
                    chunks.append(piece)
                piece = word  # on démarre un nouveau morceau avec ce mot

        # Fin de phrase : on tente de rattacher « piece » au segment courant.
        if piece:
            candidate = f"{current} {piece}".strip()
            if len(candidate) <= max_chars:
                current = candidate
            else:
                if current:
                    chunks.append(current)
                current = piece

    # N'oublie pas le dernier segment en cours.
    if current:
        chunks.append(current)

    return chunks


# ============================================================================
# 3) SYNTHÈSE AUDIO
# ============================================================================

def synthesize_audio(text):
    """Convertit « text » en audio WAV et renvoie un buffer mémoire."""
    if not text or not text.strip():
        raise ValueError("Le texte à lire est vide.")

    tokenizer, model = load_tts()

    # Fréquence d'échantillonnage du modèle (ex : 16 000 Hz).
    sampling_rate = model.config.sampling_rate
    audio_parts = []

    # On synthétise chaque segment séparément.
    for part in split_sentences(text):
        inputs = tokenizer(part, return_tensors="pt")  # texte -> tenseurs PyTorch

        # no_grad : pas de calcul de gradients (inutile en inférence) -> plus rapide.
        with torch.no_grad():
            output = model(**inputs)

        # waveform : tenseur audio -> tableau numpy float32 normalisé [-1, 1].
        waveform = output.waveform[0].cpu().numpy().astype(np.float32)
        audio_parts.append(waveform)

        # Ajoute 0,3 s de silence entre les segments (pause naturelle).
        audio_parts.append(np.zeros(int(sampling_rate * 0.3), dtype=np.float32))

    if not audio_parts:
        raise ValueError("Aucun segment audio n'a pu être généré.")

    # Concatène tous les segments en un seul signal continu.
    audio = np.concatenate(audio_parts)

    # WAV PCM 16 bits : format largement compatible avec les navigateurs.
    # On borne d'abord les valeurs dans [-1, 1], puis on convertit en entiers 16 bits.
    audio_int16 = np.clip(audio, -1.0, 1.0)
    audio_int16 = (audio_int16 * 32767).astype(np.int16)

    # Écrit le WAV dans un buffer en mémoire (pas de fichier temporaire sur disque).
    buffer = io.BytesIO()
    wavfile.write(buffer, sampling_rate, audio_int16)
    buffer.seek(0)  # replace le curseur au début pour que Flask puisse lire le buffer
    return buffer
