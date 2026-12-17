# Questions possibles — Limites et améliorations

> Ces questions arrivent presque toujours : « Quelles sont les limites de
> votre projet ? » et « Que feriez-vous ensuite ? ». Répondre honnêtement
> et précisément est un signe de maturité.

## 1. Quelles sont les limites actuelles ?

**Réponse courte :** Qualité du résumé (petit modèle, hallucinations possibles),
vitesse sur CPU, pas d'OCR, cohérence entre passages, et pas encore de tests
automatisés ni d'historique.

**Si on creuse, point par point :**

| Limite | Explication | Impact |
|---|---|---|
| Hallucinations | Le LLM peut inventer un fait ou un chiffre | Vérification humaine nécessaire |
| Modèle 1,5 B | Capacité limitée vs modèles géants | Résumés parfois répétitifs ou superficiels |
| Pas d'OCR | Un PDF scanné est une image sans texte | Erreur « aucun texte trouvé » |
| Passages indépendants | 550 mots résumés séparément | Perte de cohérence globale, répétitions |
| Lenteur sur CPU | Génération token par token | Plusieurs minutes possibles |
| Progression estimée | Barre non connectée au serveur | Fin réelle seulement au rechargement |
| Pas de tests | Aucun test automatisé dans le dépôt | Régressions possibles |
| Pas d'auth | Application locale sans compte | Pas prête pour le web public |
| Mémoire seule | Aucune sauvegarde | Résultat perdu au rechargement |
| TTS robotique | Voix de synthèse simple | Rendu moins naturel qu'une voix premium |

## 2. Comment améliorer la qualité du résumé ?

**Réponse courte :** En ajoutant une seconde passe de synthèse globale, un
meilleur modèle, et des contraintes plus fines dans le prompt.

**Si on creuse :**
1. **Map-reduce** : résumer chaque passage, puis résumer l'ensemble des
   résumés en une synthèse cohérente.
2. **Modèle plus grand** ou spécialisé (via `SUMMARIZER_MODEL`).
3. **Prompt plus riche** : exiger des citations du texte source pour réduire
   les hallucinations.
4. **Fine-tuning léger (LoRA)** sur des paires document/résumé françaises.
5. **Validation** : comparer le résumé au texte source (mesures ROUGE/BERTScore).

## 3. Comment gérer les PDF scannés ?

**Réponse courte :** Il faut une étape d'OCR (reconnaissance optique de
caractères) avant le résumé.

**Si on creuse :** Solutions possibles : Tesseract OCR, EasyOCR, ou l'OCR
intégré de certains services. On pourrait détecter automatiquement un PDF
sans texte et lancer l'OCR uniquement dans ce cas.

## 4. Comment accélérer la génération ?

**Réponse courte :** Avec un GPU, un modèle quantifié ou plus petit, et une
génération en flux.

**Si on creuse :**
- `device=0` si CUDA est disponible (déjà détecté par `torch.cuda.is_available()`).
- Quantification (8/4 bits) ou formats optimisés (GGUF via llama.cpp).
- Modèle plus petit pour les machines modestes.
- Streaming des tokens : afficher le résumé au fur et à mesure au lieu
  d'attendre la fin.
- Cache des modèles en mémoire : déjà fait (`_summarizer`, `_tokenizer`, `_model`).

## 5. Comment rendre l'application plus « robuste » pour une vraie production ?

**Réponse courte :** File d'attente, serveur WSGI, authentification, HTTPS,
tests et journalisation.

**Si on creuse :**
- **File d'attente** (Celery/RQ) : la requête HTTP ne bloque plus pendant
  plusieurs minutes ; on suit l'avancement du job.
- **Waitress/Gunicorn** au lieu du serveur de développement Flask.
- **Authentification** et limitation d'usage.
- **HTTPS** derrière Nginx.
- **Tests** unitaires (pytest) sur les services et tests de routes Flask.
- **CI** : lint (ruff), tests, formatage.
- **Docker** pour reproduire l'environnement.
- **Base de données** pour l'historique (avec consentement et durée de conservation).

## 6. Quelle amélioration feriez-vous en premier ?

**Réponse courte :** Une seconde passe de synthèse globale et une vraie
progression côté serveur, car cela améliore directement le résultat et le vécu.

**Si on creuse :** Justification : la cohérence entre passages est la faiblesse
la plus visible du résumé actuel ; la fausse barre de progression est la
frustration principale pendant l'attente.

## 7. Comment améliorer la voix ?

**Réponse courte :** Utiliser un meilleur moteur TTS ou la synthèse vocale native
du navigateur.

**Si on creuse :**
- `SpeechSynthesis` (API du navigateur) : instantané, mais voix variable selon
  l'appareil.
- Modèles plus naturels (XTTS, Piper, Bark) : plus lourds mais plus réalistes.
- Découper plus finement et ajuster les pauses.
- Détecter la langue et proposer plusieurs voix.

## 8. Que se passe-t-il avec un très long document ?

**Réponse courte :** Il est découpé en plusieurs passages, résumé morceau par
morceau, ce qui peut prendre longtemps mais évite de saturer la mémoire.

**Si on creuse :** Le coût de génération est à peu près linéaire en nombre de
passages. Avec 550 mots par passage, un document de 10 000 mots = environ
19 générations. D'où l'intérêt d'une file d'attente ou d'un GPU.

## 9. Qu'est-ce que vous referiez autrement ?

**Réponse courte :** Passer plus tôt à un rendu Markdown unifié et prévoir
une vraie gestion asynchrone des longues générations.

**Si on creuse :** Le parseur Markdown existe en double (Python et JS) : une
bibliothèque commune évite les désynchronisations. Et une génération longue
dans une requête HTTP est fragile (timeouts possibles).

## 10. Le projet est-il terminé ?

**Réponse courte :** Non, c'est une version fonctionnelle et demonstrable,
pas un produit fini. C'est justement l'intérêt d'un projet étudiant : une base
solide avec des axes clairs d'amélioration.
