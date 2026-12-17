# Plan de l'exposé

Durée cible : **10 minutes** + questions (variantes 5 min / 15 min plus bas).

## 1. Accroche (30 s)

> « Aujourd'hui, un rapport de 40 pages, un mémoire ou un long PDF, c'est
> souvent plusieurs heures de lecture. SmartSummarizer AI fait le tri :
> on dépose le document, l'IA en extrait l'essentiel, et on peut même
> écouter le résultat. »

## 2. Le problème et la solution (1 min)

- Problème : trop de documents à lire, formats variés (PDF, Word, texte).
- Solution : une application web qui résume et lit à voix haute.
- Public visé : étudiants, professionnels, toute personne qui lit beaucoup.

## 3. Démonstration (2 à 3 min)

Voir le scénario de démo ci-dessous.

## 4. Architecture technique (2 min)

Montrer le schéma :

```
Flask (app.py)
 ├── document_reader.py  : lire le fichier
 ├── ai_summarizer.py    : résumer avec l'IA
 ├── markdown_renderer.py: mettre en forme
 └── speech_service.py   : générer la voix
```

Insister sur la **séparation des responsabilités** (un rôle par fichier).

## 5. L'IA utilisée (2 min)

- Qwen2.5-1.5B-Instruct : un grand modèle de langage pré-entraîné.
- Principe : on lui donne un **prompt** (consigne + texte) et il génère
  un résumé en français, en Markdown.
- Découpage en passages de 550 mots pour respecter la limite de contexte.
- `facebook/mms-tts-fra` pour la voix française.

## 6. Défis rencontrés (1 min)

- Charger un modèle une seule fois (temps de démarrage).
- Découper sans casser le sens du texte.
- Rendre le Markdown proprement côté Python **et** côté JavaScript.
- Synchroniser le surlignage karaoké avec l'audio.

## 7. Limites et améliorations (1 min)

- PDF scannés (OCR), vitesse sur CPU, hallucinations possibles,
  pas de sauvegarde d'historique, pas de tests automatisés.
- Pistes : OCR, file d'attente, streaming, GPU, meilleure voix.

## 8. Conclusion (30 s)

> « SmartSummarizer AI montre qu'on peut construire une vraie application
> d'IA utile, complète et locale, avec des outils open source. »

---

# Scénario de démonstration

## Préparation AVANT de passer

1. Lancer l'application : `python app.py` (dans le dossier du projet).
2. Ouvrir `http://127.0.0.1:5000`.
3. Préparer un document court (1 à 2 pages) : le résumé doit tenir en
   ~30 secondes sur un bon ordinateur, mais peut être plus long sur CPU.
4. **Faire chauffer les modèles** : lancer une première génération juste
   avant, pour que les modèles soient déjà chargés en mémoire.
5. Vérifier le son et le thème (clair/sombre).

## Pendant la démo

1. Importer le document (ou glisser-déposer).
2. Montrer le compteur de mots.
3. Régler la longueur sur 30 % puis générer.
4. Pendant le chargement : montrer la barre, le chrono et les messages.
5. Résultat : montrer le rendu formaté, modifier un mot → l'aperçu se met à jour.
6. Cliquer sur « Lire à voix haute » → montrer le karaoké.
7. Copier / télécharger en TXT.
8. (Optionnel) Provoquer une erreur : envoyer un `.zip` ou un PDF scanné
   pour montrer la gestion d'erreur.

## Plan B

Si la génération est trop lente : garder une **capture d'écran** du résultat
et du karaoké, et montrer le code pendant ce temps. Ne jamais rester à
attendre devant l'écran sans parler.

---

# Variantes de durée

## 5 minutes

1. Accroche (20 s)
2. Problème / solution (30 s)
3. Démo rapide (1 min)
4. Architecture (1 min)
5. IA (1 min)
6. Limites + conclusion (1 min)

## 15 minutes

Ajouter :
- une partie sur la Sécurité et la confidentialité (2 min),
- une partie sur le Front-end et l'UX (2 min),
- une démo d'erreur + une démo du mode sombre (1 min).
