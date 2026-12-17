# Questions possibles — IA, modèles et traitement du langage

## 1. Comment fonctionne un grand modèle de langage (LLM) ?

**Réponse courte :** Un LLM est un réseau de neurones entraîné à prédire le
mot suivant. On lui donne un texte (le prompt) et il génère la suite token
par token, en choisissant à chaque étape le token le plus probable.

**Si on creuse :**
- Le texte est découpé en **tokens** (morceaux de mots) par un tokenizer.
- Le modèle calcule une probabilité sur tout son vocabulaire pour le token suivant.
- Il répète l'opération jusqu'à un marqueur de fin ou une limite (`max_new_tokens`).
- Avec 1,5 milliard de paramètres, Qwen2.5-1.5B-Instruct est un « petit » LLM :
  il tient sur un ordinateur, au prix d'une qualité inférieure à des modèles géants.

## 2. Qu'est-ce qu'un token ? Combien de tokens dans un document ?

**Réponse courte :** Un token est un fragment de texte, souvent quelques
lettres ou un mot court. Un mot français peut valoir 1 à 3 tokens.

**Si on creuse :** Le découpage exact dépend du tokenizer du modèle. En pratique,
on parle de « limite de contexte » en tokens, pas en mots. C'est pour cela que
le code découpe en **mots** (550 par passage) : c'est une approximation simple
et prudente de la limite en tokens.

## 3. Pourquoi avoir choisi Qwen2.5-1.5B-Instruct ?

**Réponse courte :** Il est public, compact, comprend bien le français et
peut tourner sans GPU. Cela permet une démonstration locale sans compte ni clé API.

**Si on creuse :**
- « Instruct » signifie qu'il est affiné pour suivre des instructions (chat).
- On peut le changer via `SUMMARIZER_MODEL` (variable d'environnement).
- Compromis : petit modèle = plus rapide et accessible, mais moins précis
  qu'un modèle de 70 milliards de paramètres.

## 4. Qu'est-ce qu'un « pipeline » Hugging Face ?

**Réponse courte :** Une API qui combine automatiquement le tokenizer, le
modèle et les étapes de décodage. Un seul appel suffit pour générer du texte.

**Si on creuse :** `pipeline(task="text-generation", model=..., device=...)`
renvoie une fonction : on lui passe les messages et des options
(`max_new_tokens`, `do_sample`, `return_full_text`).

## 5. Pourquoi ne pas utiliser un pipeline « summarization » ?

**Réponse courte :** Avec la version actuelle de Transformers, le pipeline
`summarization` a été retiré. On utilise donc `text-generation` avec un
modèle de chat, en demandant explicitement un résumé dans le prompt.

**Si on creuse :** C'est un choix de compatibilité, documenté aussi dans le
README. Le principe reste le même : un prompt de résumé et un modèle génératif.

## 6. Qu'est-ce que le prompt engineering ?

**Réponse courte :** C'est l'art de rédiger la consigne pour obtenir la
bonne sortie : rôle, langue, format, contraintes, interdictions.

**Si on creuse :** Dans le projet, le prompt contient :
- un message **système** : « assistant professionnel de synthèse, réponds
  en français, ne t'invente aucun fait, supprime les répétitions » ;
- un message **utilisateur** : le pourcentage souhaité, le format Markdown
  attendu (titres `##`, listes, blocs de code) et le passage à résumer.
La structure « chat » (rôles système / utilisateur / assistant) aide le
modèle à distinguer les instructions du contenu.

## 7. Pourquoi découper le document en passages ?

**Réponse courte :** Parce qu'un modèle a une fenêtre de contexte limitée.
Un document entier ne rentrerait pas. On découpe donc en passages de 550 mots,
on résume chacun, puis on assemble.

**Si on creuse :**
- Avantage : documents longs possibles, mémoire maîtrisée.
- Inconvénient : chaque passage est résumé indépendamment. Le modèle peut
  perdre la vue globale, répéter une idée ou rater un lien entre deux passages.
- Amélioration classique : une seconde passe de résumé (« map-reduce »)
  qui résume à nouveau les résumés pour obtenir une synthèse globale.

## 8. Comment le pourcentage est-il appliqué ? Est-il exact ?

**Réponse courte :** Le pourcentage est une consigne donnée au modèle, et il
sert aussi à calculer le nombre maximal de tokens générés. C'est une
approximation, pas une mesure exacte.

**Si on creuse :**
- `max_new_tokens ≈ longueur_du_passage × pourcentage × 3`, plafonné à 700.
- Le facteur 3 laisse de la marge car un résumé structuré en Markdown
  consomme plus de tokens qu'un simple ratio de mots.
- Le résultat est ensuite coupé à la dernière phrase complète
  (`_trim_to_last_sentence`).

## 9. Qu'est-ce qu'une hallucination ? Comment la limitez-vous ?

**Réponse courte :** Une hallucination, c'est quand le modèle invente un fait,
un chiffre ou une source. On ne peut pas l'éliminer, mais on la limite.

**Si on creuse :**
- Instructions fermes : « respecte fidèlement le texte, n'invente aucun fait ».
- `do_sample=False` : génération déterministe (pas d'aléatoire).
- Texte source fourni intégralement au modèle.
- Découpage : moins de contenu à la fois = moins de dérive.
- Mais un LLM reste probabiliste : la vérification humaine reste nécessaire.
  C'est une limite assumée, affichée aussi dans le dossier « limites ».

## 10. Quelle est la différence entre résumé extractif et résumé abstractif ?

**Réponse courte :** Extractif = on recopie des phrases du document.
Abstractif = on reformule avec ses propres mots. Notre IA est abstractive.

**Si on creuse :** L'extractif est plus fidèle mais moins fluide (algorithme
de type TextRank possible). L'abstractif est plus naturel mais peut déformer
l'information. Un bon compromis serait de citer les passages sources.

## 11. Pourquoi `do_sample=False` ?

**Réponse courte :** Pour une sortie déterministe et fidèle : le même document
donne le même résumé, sans créativité aléatoire.

**Si on creuse :** Avec `do_sample=True` on pourrait ajouter
`temperature`/`top_p` pour varier les formulations. Ici, on privilégie la
stabilité et la fidélité au document.

## 12. Qu'est-ce que la synthèse vocale (TTS) ? Comment ça marche ?

**Réponse courte :** Le TTS transforme du texte en son. On utilise le modèle
VITS `facebook/mms-tts-fra`, qui produit directement une forme d'onde audio
en français.

**Si on creuse :**
- Le texte est d'abord normalisé et découpé en segments courts (250 caractères).
- Le tokenizer du modèle convertit chaque segment en identifiants.
- VITS génère un signal audio (tenseur) à une fréquence d'échantillonnage
  donnée par le modèle.
- Les morceaux sont concaténés avec 0,3 s de silence entre eux.
- L'amplitude est bornée à [-1, 1], puis convertie en entiers 16 bits pour un WAV.

## 13. Pourquoi convertir l'audio en PCM 16 bits ?

**Réponse courte :** Parce que c'est le format WAV le plus compatible avec
tous les navigateurs.

**Si on creuse :** Le modèle produit des nombres flottants entre -1 et 1.
Le PCM 16 bits les stocke sur des entiers entre -32768 et 32767 : un fichier
plus lourd mais universellement lisible. Le buffer est ensuite envoyé par Flask
en `audio/wav` (`send_file`), sans écrire de fichier sur le disque.

## 14. Comment la voix et le texte restent-ils synchronisés (karaoké) ?

**Réponse courte :** On attribue un « poids » à chaque mot (longueur + pause),
on calcule la position de lecture audio, et on en déduit le mot en cours.

**Si on creuse :**
- `wordWeight` : nombre de lettres, +4 si le mot finit une phrase, +2 après une virgule.
- Les poids sont cumulés une fois (`buildKaraokeWords`).
- À chaque image d'animation, `currentTime / duration` donne un pourcentage,
  multiplié par le poids total, puis recherché par **dichotomie**
  (`findWordIndex`, complexité O(log n)).
- `requestAnimationFrame` synchronise l'animation avec la fréquence d'écran.

## 15. Est-ce que ça marche sans Internet ?

**Réponse courte :** Oui, une fois les modèles téléchargés. Sans Internet,
le premier lancement échoue car il doit récupérer les modèles sur Hugging Face.

**Si on creuse :** Les modèles sont mis en cache localement par Hugging Face.
Ensuite, l'inférence est purement locale. C'est un vrai atout pour la
confidentialité et la démonstration hors ligne.

## 16. Quelle est la différence avec ChatGPT ?

**Réponse courte :** ChatGPT est un service distant, propriétaire et payant.
Ici, c'est un modèle open source qui tourne sur la machine de l'utilisateur,
dans une application dédiée à une tâche précise.

**Si on creuse :** Différences : vie privée (pas d'envoi des documents),
contrainte matérielle (plus limité), et personnalisation complète
(le pipeline, le prompt, l'interface sont à nous).

## 17. Est-ce que vous avez entraîné le modèle ?

**Réponse courte :** Non. Nous utilisons des modèles pré-entraînés en
inférence. Le travail réalisé est l'application : pipeline, prompt,
interface, gestion des erreurs.

**Si on creuse :** Entraîner un LLM coûte des millions d'euros en calcul.
Le fine-tuning léger serait une évolution possible (LoRA) pour spécialiser
le modèle au résumé de documents français.
