# Questions possibles — Front-end et expérience utilisateur

## 1. Qu'est-ce qu'un template Jinja ?

**Réponse courte :** C'est un fichier HTML enrichi de balises Python :
`{{ variable }}` affiche une valeur, `{% if %}` / `{% for %}` ajoutent de la logique.

**Si on creuse :**
- `{{ summary_html | safe }}` affiche du HTML sans l'échapper (contrôlé).
- `{{ original_text }}` est échappé automatiquement : le texte de l'utilisateur
  ne peut pas injecter de HTML.
- `{{ url_for('static', filename='css/style.css') }}` génère l'URL correcte.
- `{% if summary %}` n'affiche le panneau résultat que s'il y a un résultat.

## 2. Pourquoi le JavaScript n'est-il pas dans le HTML ?

**Réponse courte :** Pour séparer la structure (HTML), le style (CSS) et
le comportement (JS). C'est plus lisible et réutilisable.

**Si on creuse :** Un seul fichier `main.js` organise le code par sections
commentées : compteur, pourcentage, import, chargement, thème, Markdown,
karaoké, actions. Pas de framework (React/Vue) car l'interface est simple :
le JavaScript natif suffit.

## 3. Comment fonctionne le glisser-déposer ?

**Réponse courte :** On écoute les événements `dragenter`, `dragover`,
`dragleave` et `drop` sur la zone d'import. On empêche le comportement par
défaut, on ajoute une classe visuelle, et au dépôt on remplit l'input fichier.

**Si on creuse :**
- `event.preventDefault()` empêche le navigateur d'ouvrir le fichier dans un onglet.
- `documentInput.files = event.dataTransfer.files` remplit l'input.
- On déclenche `new Event("change")` pour mettre à jour le nom affiché.

## 4. Pourquoi le Markdown est-il converti deux fois (Python ET JavaScript) ?

**Réponse courte :** La version Python sert à l'affichage initial de la page.
La version JavaScript sert à mettre à jour l'aperçu en direct quand on modifie
le résumé, sans recharger la page.

**Si on creuse :**
- `markdown_renderer.py` : rendu côté serveur, intégré au HTML renvoyé.
- `renderMarkdownToHtml` dans `main.js` : même logique côté client,
  déclenchée 250 ms après la dernière frappe (anti-rebond).
- Les deux échappent le HTML avant de formater : la sécurité est assurée
  des deux côtés. C'est un petit « parseur » maison, limité au sous-ensemble
  de Markdown produit par le prompt (titres, listes, gras, italique, code).

## 5. Pourquoi ne pas utiliser une bibliothèque Markdown ?

**Réponse courte :** Le sous-ensemble utilisé est petit, et un parseur maison
évite une dépendance supplémentaire (et une conversion différente serveur/client).

**Si on creuse :** Limite assumée : pas de tableaux, pas de liens cliquables,
pas de listes imbriquées. Une évolution simple serait `mistune` côté Python
et `markdown-it` côté JS, avec exactement la même configuration.

## 6. Comment le compteur de mots marche-t-il ?

**Réponse courte :** On écoute la saisie dans la zone de texte, on découpe sur
les espaces (`split(/\s+/)`) et on affiche le nombre.

**Si on creuse :** `trim()` évite de compter un mot vide, et l'accord
singulier/pluriel est géré (`mot` / `mots`).

## 7. À quoi servent les boutons prédéfinis (20 %, 30 %...) ?

**Réponse courte :** Ce sont des raccourcis qui règlent le curseur sur une
valeur, avec un style indiquant le choix actif.

**Si on creuse :** Le clic change `input.value`, puis déclenche un événement
`input` pour réutiliser la même fonction de mise à jour que le curseur
(`updatePresets`) : une seule logique pour deux contrôles.

## 8. Comment fonctionne le mode sombre ?

**Réponse courte :** On ajoute ou retire la classe `dark-theme` sur `<body>`,
et le choix est mémorisé dans `localStorage` pour la prochaine visite.

**Si on creuse :** Le CSS redéfinit les couleurs sous `body.dark-theme`.
Le `try/catch` autour de `localStorage` évite un plantage en navigation privée
stricte, où le stockage peut être refusé.

## 9. Pourquoi la barre de progression n'atteint-elle jamais 100 % ?

**Réponse courte :** C'est une estimation visuelle, pas une mesure réelle.
Elle tend vers 95 % et la vraie fin est signalée par le rechargement de la page.

**Si on creuse :** La formule `100 × (1 − e^(−t/70))` simule une progression
rapide au début puis très lente. Pour une vraie progression, il faudrait une
file d'attente côté serveur et un flux d'événements (Server-Sent Events ou WebSocket).

## 10. Comment le résumé est-il rendu modifiable ?

**Réponse courte :** Le résumé est placé dans un `<textarea>` : on peut le
modifier avant de le copier, de le télécharger ou de l'écouter.

**Si on creuse :** L'aperçu formaté se met à jour après chaque modification,
et l'audio en cours de lecture est mis en pause quand on édite.
C'est une décision UX : ne pas lire un texte qui n'existe plus.

## 11. Comment l'audio est-il généré puis lu ?

**Réponse courte :** Le JavaScript envoie le résumé en JSON à `/generate-audio`.
Flask renvoie un WAV binaire. On crée une URL temporaire (`URL.createObjectURL`)
et on la donne au lecteur `<audio>`, qui lit automatiquement.

**Si on creuse :**
- `fetch` avec `method: "POST"` et `Content-Type: application/json`.
- En cas d'erreur, on lit le JSON `{ "error": ... }` renvoyé par Flask.
- L'ancienne URL est libérée (`revokeObjectURL`) pour éviter les fuites mémoire.
- Le bouton est désactivé pendant la génération (`finally` le réactive toujours).

## 12. Le site est-il responsive ?

**Réponse courte :** Oui, grâce à deux points de rupture : 900 px et 760 px.

**Si on creuse :** À 900 px, la grille à deux colonnes devient une seule
colonne (`.workspace { grid-template-columns: 1fr; }`). À 760 px, les marges,
les coins arrondis et les tailles de police diminuent. `clamp()` ajuste
aussi la hauteur du hero et la taille du titre selon la largeur.

## 13. Et l'accessibilité ?

**Réponse courte :** Plusieurs bonnes pratiques sont appliquées :
`lang="fr"`, `aria-label`, `role="alert"` sur les erreurs, `aria-live`
sur le chargement, et des contrastes travaillés.

**Si on creuse :** Limites : le bouton « Générer » change de libellé en JS
mais il faudrait vérifier l'annonce aux lecteurs d'écran ; le karaoké est
purement visuel ; les contrastes de certains textes gris pourraient être
améliorés (norme WCAG AA).

## 14. Pourquoi des icônes SVG ?

**Réponse courte :** Elles restent nettes à toutes les tailles, se colorent
avec `currentColor` et n'ajoutent aucun fichier externe.

**Si on creuse :** Les icônes sont définies une seule fois dans un sprite
(`<symbol>`) puis réutilisées avec `<use href="#i-nom"/>`, ce qui évite de
dupliquer le code SVG dans la page.
