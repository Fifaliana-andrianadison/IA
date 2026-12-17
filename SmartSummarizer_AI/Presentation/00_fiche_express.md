# Fiche express — les chiffres et idées clés

À relire juste avant l'oral.

## En une phrase

> SmartSummarizer AI est une application web locale qui prend un document
> (PDF, DOCX ou TXT), en produit un résumé structuré avec une IA, puis peut
> le lire à voix haute en français.

## Les modèles

| Usage | Modèle | Type |
|---|---|---|
| Résumé | `Qwen/Qwen2.5-1.5B-Instruct` | LLM de 1,5 milliard de paramètres |
| Voix française | `facebook/mms-tts-fra` | VITS (synthèse vocale) |

Les deux tournent **localement** avec PyTorch + Transformers.
Aucune API externe n'est appelée pendant le traitement.

## Les chiffres à connaître

- Taille maximale d'un fichier : **20 Mo** (`MAX_UPLOAD_MB`).
- Formats acceptés : **PDF, DOCX, TXT**.
- Longueur du résumé réglable de **10 à 80 %**, valeur par défaut **40 %**.
- Découpage du texte : **550 mots** par passage.
- Génération : au maximum **700 tokens** par passage.
- Texte minimum pour résumer : **10 mots**.
- Audio : segments de **250 caractères** maximum, **0,3 s** de silence entre eux,
  WAV **PCM 16 bits**.
- Barre de progression : estimation qui tend vers **95 %** (pas une mesure réelle).
- Rendu de l'aperçu après édition : délai de **250 ms** (anti-rebond).

## La chaîne complète

```
Navigateur
   │  formulaire POST (fichier ou texte + pourcentage)
   ▼
app.py  ── validation, sécurité, orchestration
   │
   ├─► document_reader.py   PDF/DOCX/TXT ─► texte
   ├─► ai_summarizer.py     texte ─► résumé Markdown
   └─► markdown_renderer.py Markdown ─► HTML
   ▼
index.html + main.js  (affichage, édition, karaoké)
   │  fetch POST /generate-audio
   ▼
speech_service.py  texte ─► WAV ─► lecteur audio
```

## Les trois idées fortes à défendre

1. **Tout est local** : les documents ne partent pas sur un serveur distant.
2. **Pipeline modulaire** : chaque service a une seule responsabilité,
   ce qui rend le code lisible et testable.
3. **Expérience complète** : import, résumé réglable, édition, export,
   audio et surlignage karaoké.

## Ce qu'il ne faut PAS dire

- ❌ « J'ai entraîné un modèle d'IA. » → on **utilise** des modèles pré-entraînés.
- ❌ « Le résumé est toujours exact. » → un LLM peut se tromper (hallucination).
- ❌ « Le pourcentage est exact. » → c'est une consigne approximative donnée au modèle.
- ❌ « Ça marche avec n'importe quel PDF scanné. » → sans OCR, un PDF image ne donne rien.
