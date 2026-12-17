import io
import re
import numpy as np
import torch
from scipy.io import wavfile
from transformers import AutoTokenizer, VitsModel

MODEL_NAME = "facebook/mms-tts-fra"

_tokenizer = None
_model = None


def load_tts():
    """Charge le modèle de synthèse vocale française une seule fois."""
    global _tokenizer, _model

    if _tokenizer is None or _model is None:
        _tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
        _model = VitsModel.from_pretrained(MODEL_NAME)
        _model.eval()

    return _tokenizer, _model


def split_sentences(text, max_chars=250):
    """Découpe le texte en segments courts, de préférence à une limite de mot."""
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    chunks = []
    current = ""

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        words = sentence.split()
        piece = ""

        for word in words:
            candidate = f"{piece} {word}".strip()
            if len(candidate) <= max_chars:
                piece = candidate
            else:
                if piece:
                    if current:
                        chunks.append(current)
                        current = ""
                    chunks.append(piece)
                piece = word

        if piece:
            candidate = f"{current} {piece}".strip()
            if len(candidate) <= max_chars:
                current = candidate
            else:
                if current:
                    chunks.append(current)
                current = piece

    if current:
        chunks.append(current)

    return chunks


def synthesize_audio(text):
    if not text or not text.strip():
        raise ValueError("Le texte à lire est vide.")

    tokenizer, model = load_tts()
    sampling_rate = model.config.sampling_rate
    audio_parts = []

    for part in split_sentences(text):
        inputs = tokenizer(part, return_tensors="pt")
        with torch.no_grad():
            output = model(**inputs)

        waveform = output.waveform[0].cpu().numpy().astype(np.float32)
        audio_parts.append(waveform)
        audio_parts.append(np.zeros(int(sampling_rate * 0.3), dtype=np.float32))

    if not audio_parts:
        raise ValueError("Aucun segment audio n'a pu être généré.")

    audio = np.concatenate(audio_parts)
    # WAV PCM 16 bits : format largement compatible avec les navigateurs.
    audio_int16 = np.clip(audio, -1.0, 1.0)
    audio_int16 = (audio_int16 * 32767).astype(np.int16)

    buffer = io.BytesIO()
    wavfile.write(buffer, sampling_rate, audio_int16)
    buffer.seek(0)
    return buffer
