# SmartSummarizer AI

Application web Flask unique qui réunit **deux outils** dans la même interface (une seule commande, un seul port `5000`) :

1. **Résumé intelligent** (`/`) — résume des documents avec l'API **Groq** (cloud, rapide) ou localement avec Hugging Face Transformers et Qwen2.5 1.5B Instruct. Synthèse vocale française via `facebook/mms-tts-fra`.
2. **Extraction CIN malagasy** (`/cin`) — lit les photos recto/verso d'une carte d'identité nationale avec le modèle multimodal Groq `qwen/qwen3.8-27b` (projet « cin-extractor » intégré).

La navigation entre les deux outils se fait via la barre supérieure. Le thème clair/sombre est partagé.

## Fonctionnalités

### Résumé
- Saisie directe de texte.
- Import de fichiers PDF, DOCX et TXT.
- Résumé réglable entre 10 et 80 %.
- Résumé modifiable dans le navigateur.
- Copie et téléchargement TXT.
- Lecture audio en français (avec surlignage « karaoké »).

### Extraction CIN
- Import des photos recto et/ou verso (aperçu dans le navigateur).
- Extraction des 13 champs d'une CIN malgache (nom, prénoms, naissance, filiation, etc.).
- Correction automatique du **sexe** déduit du 6ᵉ caractère du numéro CIN (1/I/L = Masculin, 2 = Féminin).
- Vérification et retouche des champs avant copie JSON ou téléchargement TXT.

## Prérequis

- Python 3.12 recommandé sous Windows.
- Connexion Internet au premier lancement pour télécharger les modèles (mode local).
- Une [clé d'API Groq](https://console.groq.com/keys) si vous voulez le mode cloud (recommandé sans GPU).

## Installation sous Windows PowerShell

Placez-vous dans le dossier du projet :

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

Installez PyTorch. Pour une installation CPU standard :

```powershell
pip install torch
```

Puis installez les dépendances :

```powershell
pip install -r requirements.txt
```

Créez le fichier `.env` à partir de `.env.example` :

```powershell
Copy-Item .env.example .env
```

Démarrez l'application :

```powershell
python app.py
```

Ouvrez ensuite :

- Résumé : `http://127.0.0.1:5000/`
- Extraction CIN : `http://127.0.0.1:5000/cin`

Note : la clé `GROQ_API_KEY` du former projet `cin-extractor/.env` a été reprise dans le `.env` principal. Les deux outils utilisent la même clé. Le dossier `cin-extractor/` est conservé à titre de référence mais n'est plus nécessaire pour démarrer.

Sur Windows, le rechargement automatique est désactivé (`use_reloader=False`) pour éviter l'erreur `OSError: [WinError 10038]` de Werkzeug. Après une modification du code, relancez avec **Ctrl+C** puis `python app.py`.

## Utiliser Groq (recommandé sans GPU)

Dans le fichier `.env` :

```ini
SUMMARIZER_PROVIDER=groq
GROQ_API_KEY=gsk_votre_cle_ici
GROQ_MODEL=qwen/qwen3.8-27b
```

Le résumé est alors calculé sur les serveurs Groq : **aucun modèle de 3 Go à charger en RAM**, génération en quelques secondes. La clé est gratuite (avec limites de débit) sur https://console.groq.com/keys.

- `SUMMARIZER_PROVIDER=auto` (défaut) : Groq est utilisé dès que `GROQ_API_KEY` est renseignée, sinon le modèle local prend le relais.
- `SUMMARIZER_PROVIDER=local` : force le mode Hugging Face même si une clé est présente.
- Modèles Groq possibles : `qwen/qwen3.8-27b` (défaut), `allam-2-7b`, `openai/gpt-oss-120b`, `openai/gpt-oss-20b`. Attention : les modèles `gpt-oss` « réfléchissent » avant de répondre et peuvent renvoyer un résumé vide si `SUMMARIZER_MAX_NEW_TOKENS` est trop bas.

## Modèles utilisés

- Résumé (Groq) : `GROQ_MODEL` — `qwen/qwen3.8-27b` par défaut
- Résumé (local) : `Qwen/Qwen2.5-1.5B-Instruct` (`SUMMARIZER_MODEL`)
- Voix française : `facebook/mms-tts-fra`
- Extraction CIN (vision + OCR) : `CIN_GROQ_MODEL` — `qwen/qwen3.8-27b` par défaut (multimodal Groq)

Aucun serveur Ollama n'est utilisé. En mode local, les modèles sont exécutés directement depuis Python avec Transformers et PyTorch.

## Réglage du temps de génération (sans GPU)

Le modèle Qwen 1,5 B fonctionne ici **sur CPU** : le temps dépend presque
uniquement du nombre de tokens générés. Les valeurs par défaut sont volontairement
limitées pour éviter les requêtes de 20+ minutes qui se terminent par un timeout :

| Variable `.env` | Défaut | Rôle |
|---|---|---|
| `SUMMARIZER_CHUNK_WORDS` | `550` | Mots par passage envoyé au modèle |
| `SUMMARIZER_MAX_NEW_TOKENS` | `220` | Plafond de tokens générés par passage |
| `SUMMARIZER_MAX_WORDS` | `6000` | Au-delà, le document est tronqué et un avertissement est ajouté au résumé |

Un PDF très long est donc résumé sur ses 6 000 premiers mots. Augmentez
`SUMMARIZER_MAX_WORDS` si vous avez plus de temps/puissance, ou diminuez
`SUMMARIZER_MAX_NEW_TOKENS` si la génération reste trop lente.

## Remarques

- Le premier lancement télécharge les modèles et peut être long.
- Le modèle de résumé Qwen est public : aucun compte ni licence à accepter.
- Transformers 5 ne fournit plus le pipeline `summarization` ; le projet utilise `text-generation` avec un modèle de chat.
- Le modèle TTS peut également nécessiter un téléchargement initial.
- Un PDF constitué uniquement d'images nécessite une étape OCR qui n'est pas incluse dans cette version.
- La synthèse vocale peut être lente sur un ordinateur sans GPU.
