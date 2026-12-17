# Questions « pièges » et réponses prêtes

Ces questions visent souvent à tester si vous maîtrisez vraiment ce que vous
présentez. Règle d'or : **ne jamais bluffer**. Si vous ne savez pas, dites-le
et proposez comment vous chercheriez.

---

## « C'est ChatGPT que vous avez utilisé ? »

**Non.** J'utilise `Qwen2.5-1.5B-Instruct`, un modèle open source exécuté
localement avec Transformers. Aucune API externe n'intervient dans le
traitement des documents. L'interface et le pipeline sont développés
pour cette application.

---

## « Vos documents partent sur Internet ? »

**Non, pas pendant le traitement.** Les modèles sont téléchargés une première
fois depuis Hugging Face, puis l'inférence se fait entièrement sur la machine.
Les documents ne sont ni envoyés ni stockés : tout est traité en mémoire.

*Nuance honnête :* le premier lancement nécessite une connexion pour
télécharger les modèles.

---

## « Pourquoi le README parle de Llama alors que le code utilise Qwen ? »

**Ancienne ligne de documentation.** Le modèle réellement utilisé est
`Qwen/Qwen2.5-1.5B-Instruct` (visible dans `services/ai_summarizer.py`).
La documentation a été corrigée. C'est un bon exemple de l'importance de
garder le code et la doc synchronisés.

---

## « Donc votre IA invente parfois ? »

**Oui, comme tout LLM.** On parle d'hallucination. Le prompt impose de ne rien
inventer et `do_sample=False` rend la sortie déterministe, mais on ne peut pas
garantir à 100 % la fidélité. La vérification humaine reste nécessaire.
C'est une limite documentée du projet.

---

## « Le pourcentage est-il vraiment respecté ? »

**Approximativement.** C'est une consigne donnée au modèle et une borne sur
le nombre de tokens générés, pas une mesure exacte de la longueur finale.
Le résumé est aussi coupé à la dernière phrase complète.

---

## « Ça marche avec n'importe quel PDF ? »

**Non.** Les PDF contenant du texte, oui. Les PDF scannés (images) non :
il faudrait une étape OCR, absente de cette version. L'application affiche
d'ailleurs un message explicite dans ce cas.

---

## « Pourquoi c'est lent ? »

Parce que la génération se fait token par token sur un modèle de 1,5 milliard
de paramètres, souvent sur CPU. Le premier chargement est encore plus long.
Sur GPU, ce serait nettement plus rapide. La barre de progression est une
estimation, pas une mesure réelle.

---

## « Votre barre de progression est fausse ? »

**C'est une estimation visuelle assumée.** Elle tend vers 95 % et ne prétend
pas mesurer le travail du serveur. Une vraie progression demanderait une file
d'attente et un flux d'événements. C'est une amélioration identifiée.

---

## « Combien de paramètres a votre modèle ? Et c'est quoi un paramètre ? »

**1,5 milliard pour Qwen2.5-1.5B-Instruct.** Un paramètre est un nombre
appris pendant l'entraînement (poids des connexions du réseau de neurones).
Plus il y en a, plus le modèle est capable, mais plus il coûte cher en calcul
et en mémoire. Le « 1.5B » du nom signifie 1,5 billion (milliard en français).

---

## « Quel est le contexte maximal du modèle ? Pourquoi 550 mots ? »

Le contexte est la quantité maximale de tokens que le modèle peut lire et
générer en une fois. Le découpage à 550 mots est une approximation prudente
pour rester loin de cette limite, en laissant de la place au prompt et à la
réponse. Ce n'est pas une mesure exacte en tokens.

---

## « Vous avez fait de l'apprentissage automatique ? »

**On utilise** un modèle pré-entraîné. Le travail réalisé est l'ingénierie
autour : pipeline de traitement, prompt, interface, audio, gestion d'erreurs.
Un fine-tuning serait une évolution possible.

---

## « Qu'est-ce que vous avez codé vous-même ? »

L'application Flask, les services (lecture de documents, chunking, prompt,
nettoyage), le convertisseur Markdown, l'interface, le JavaScript (karaoké,
glisser-déposer, audio) et la gestion d'erreurs. Les modèles IA, eux, sont
des briques open source.

---

## « Pourquoi ne pas appeler l'API d'OpenAI ? »

**Trois raisons :** la confidentialité (les documents resteraient locaux),
le coût (aucune facturation à l'usage), et le côté pédagogique (comprendre
tout le pipeline plutôt que masquer une API). L'inconvénient assumé :
une qualité inférieure à un modèle géant.

---

## « Et le RGPD ? »

**Points positifs :** traitement local, aucune donnée stockée, aucun profilage,
aucun transfert à un tiers.
**Points à vérifier :** les licences des modèles utilisés, et le cas échéant,
l'information des utilisateurs. Pour un usage réel, il faudrait aussi sécuriser
l'accès et documenter la conservation (ici nulle).

---

## « Pourquoi le CSS est-il si long pour une app simple ? »

Il gère beaucoup de détails visuels : thème clair/sombre, responsive,
animations, karaoké, blocs de code, formulaires. Le CSS est aussi commenté par
sections pour rester lisible. La complexité visuelle est un choix d'UX.

---

## « Est-ce que le code est testé ? »

**Pas encore.** C'est une limite reconnue. Une suite pytest couvrirait en
priorité : l'extraction de texte, le chunking, le nettoyage Markdown et la
route `/generate-audio`. On peut aussi tester sans lancer les modèles en
« mockant » les fonctions lourdes.

---

## « Qu'est-ce qui était le plus difficile ? »

Exemples honnêtes possibles :
- faire cohabiter l'ancien et le nouveau Markdown (serveur + client),
- synchroniser le karaoké avec l'audio sans estimer le temps de chaque mot,
- gérer les modèles lourds et le chargement unique en mémoire,
- garder une interface claire malgré un pipeline complexe.

---

## « Si je vous donne un document en anglais ? »

Le prompt demande une réponse en français et le TTS est français. Un document
anglais sera probablement résumé en français par le modèle (il comprend
plusieurs langues), mais la qualité peut varier. Une vraie application
multilingue changerait le prompt et le modèle TTS selon la langue détectée.

---

## « Pourquoi plusieurs fichiers Python et un seul JS ? »

Le back-end a quatre responsabilités bien distinctes (lire, résumer,
formater, parler) : les séparer facilite les tests et les remplacements.
Le front-end est une seule page avec un seul script : un découpage
supplémentaire serait artificiel à cette taille.

---

## La question à laquelle on ne sait pas répondre

**Ne jamais inventer.** Formule sûre :

> « Je n'ai pas la réponse exacte en tête. Je sais en revanche que ce point se
> trouve dans [tel fichier / telle documentation], et je vérifierais en
> regardant [le code / les logs / la fiche du modèle]. »
