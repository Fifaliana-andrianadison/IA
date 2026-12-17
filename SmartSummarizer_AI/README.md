# SmartSummarizer AI

Application web Flask qui résume des documents avec Hugging Face Transformers et le modèle Meta Llama 3.2 1B Instruct. La synthèse vocale française utilise `facebook/mms-tts-fra`.

## Fonctionnalités

- Saisie directe de texte.
- Import de fichiers PDF, DOCX et TXT.
- Résumé réglable entre 10 et 80 %.
- Résumé modifiable dans le navigateur.
- Copie et téléchargement TXT.
- Lecture audio en français.

## Prérequis

- Python 3.12 recommandé sous Windows.
- Connexion Internet au premier lancement pour télécharger les modèles.
- Accès Hugging Face au modèle Meta Llama 3.2 1B Instruct : accepter les conditions du modèle sur Hugging Face et s'authentifier.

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

Connectez-vous à Hugging Face après avoir accepté les conditions du modèle Meta :

```powershell
hf auth login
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

`http://127.0.0.1:5000`

## Modèles utilisés

- Résumé : `Qwen/Qwen2.5-1.5B-Instruct` (modifiable via la variable `SUMMARIZER_MODEL`)
- Voix française : `facebook/mms-tts-fra`

Aucun serveur Ollama n'est utilisé. Les modèles sont exécutés directement depuis Python avec Transformers et PyTorch.

## Remarques

- Le premier lancement télécharge les modèles et peut être long.
- Le modèle de résumé Qwen est public : aucun compte ni licence à accepter.
- Transformers 5 ne fournit plus le pipeline `summarization` ; le projet utilise `text-generation` avec un modèle de chat.
- Le modèle TTS peut également nécessiter un téléchargement initial.
- Un PDF constitué uniquement d'images nécessite une étape OCR qui n'est pas incluse dans cette version.
- La synthèse vocale peut être lente sur un ordinateur sans GPU.
