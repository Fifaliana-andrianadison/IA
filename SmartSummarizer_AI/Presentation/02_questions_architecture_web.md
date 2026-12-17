# Questions possibles — Architecture web et code

## 1. Qu'est-ce que Flask ? Pourquoi ce framework ?

**Réponse courte :** Flask est un micro-framework web en Python. Il fournit
le minimum (routes, requêtes, réponses, templates) sans imposer de structure
lourde. C'est parfait pour une application de cette taille.

**Si on creuse :**
- Alternative : Django (plus complet mais plus lourd), FastAPI (idéal pour
  une API pure, mais ici on a besoin de pages HTML).
- Flask utilise le moteur de template **Jinja2** pour mélanger HTML et
  variables Python (`{{ summary }}`, `{% if %}`).

## 2. Comment fonctionne une requête dans votre application ?

**Réponse courte :** Le navigateur envoie le formulaire en POST sur `/`.
Flask reçoit la requête, lit le fichier et les champs, appelle les services,
puis renvoie une page HTML complète avec le résultat.

**Si on creuse :**
1. `@app.route("/", methods=["GET", "POST"])` associe l'URL à la fonction `index()`.
2. GET : on affiche la page vide.
3. POST : `request.form` contient les champs texte, `request.files` le fichier.
4. La fonction appelle `extract_text_from_file`, puis `generate_summary`.
5. `render_template("index.html", ...)` construit la réponse HTML.
6. Le reste (audio) passe par une seconde route `/generate-audio` en JSON.

## 3. Pourquoi plusieurs fichiers Python au lieu d'un seul ?

**Réponse courte :** Pour séparer les responsabilités : lire un fichier,
résumer, mettre en forme et générer la voix sont quatre métiers différents.
Chaque fichier peut être compris, testé et remplacé indépendamment.

**Si on creuse :**
- `app.py` = orchestrateur (routes, validation, erreurs).
- `services/*.py` = logique métier réutilisable.
- Le dossier `services` est un **package** (grâce à `__init__.py`).
- On parle aussi de **modularité** et de **faible couplage**.

## 4. Comment un fichier est-il envoyé puis traité ?

**Réponse courte :** Le formulaire est en `multipart/form-data`. Flask expose
le fichier via `request.files.get("document")`. On nettoie son nom, on vérifie
son extension, puis un lecteur adapté extrait le texte.

**Si on creuse :**
- `enctype="multipart/form-data"` est indispensable pour les fichiers.
- `secure_filename()` empêche un nom malveillant comme `../../etc/passwd`.
- PDF → PyMuPDF, DOCX → python-docx, TXT → lecture avec détection d'encodage
  (UTF-8, UTF-8 BOM, cp1252, latin-1).
- Le fichier est traité **en mémoire**, il n'est pas écrit sur le disque.

## 5. Comment gérez-vous les erreurs ?

**Réponse courte :** Chaque erreur connue lève une exception avec un message
en français, attrapée par `index()`, affichée dans un bandeau rouge. Les
erreurs inattendues sont aussi journalisées côté serveur.

**Si on creuse :**
- `app.logger.exception(...)` écrit la trace complète dans les logs.
- L'utilisateur ne voit qu'un message lisible, pas la trace technique.
- L'erreur 413 (fichier trop lourd) a son propre gestionnaire
  (`@app.errorhandler(413)`) qui réaffiche la page avec un message clair.

## 6. Quelles sécurités avez-vous mises en place ?

**Réponse courte :** Liste blanche d'extensions, nettoyage du nom de fichier,
limite de taille, échappement HTML, et aucune donnée stockée sur disque.

**Si on creuse :**
- `secure_filename` contre le **path traversal**.
- `ALLOWED_EXTENSIONS` contre l'envoi de fichiers exécutables.
- `MAX_CONTENT_LENGTH` contre les envois géants (déni de service simple).
- `html.escape` dans le renderer Markdown, et **auto-échappement Jinja** :
  un `<script>` écrit dans le document ne s'exécute pas dans la page.
- Le filtre `| safe` n'est utilisé que sur le HTML produit par notre propre
  convertisseur, jamais sur du texte brut venu de l'utilisateur.
- Pas de base de données : rien à injecter (pas de SQL), rien à voler.

**Limites honnêtes :** pas d'authentification, pas de HTTPS, mode debug activé
par défaut pour le développement. En production, il faudrait un vrai serveur
(Waitress/Gunicorn), une clé secrète forte et un accès protégé.

## 7. Pourquoi l'application tourne-t-elle sur 127.0.0.1 ?

**Réponse courte :** Parce que c'est une application locale : seul le poste
qui la lance y accède. C'est plus sûr pour manipuler des documents personnels.

**Si on creuse :** `host="127.0.0.1"` = boucle locale. Pour l'ouvrir au réseau,
il faudrait `0.0.0.0` et ajouter authentification + HTTPS.

## 8. Où sont stockés les documents et les résumés ?

**Réponse courte :** Nulle part. Tout est traité en mémoire pendant la requête,
puis oublié. Il n'y a ni base de données ni fichier sauvegardé.

**Si on creuse :** C'est un choix pour la **confidentialité**. Conséquence :
recharger la page perd le résultat (sauf si on le copie/télécharge).

## 9. Comment configurer l'application ?

**Réponse courte :** Avec un fichier `.env` chargé par `python-dotenv`.

**Si on creuse :** Variables disponibles :
- `FLASK_SECRET_KEY` : clé de signature Flask.
- `MAX_UPLOAD_MB` : taille maximale d'upload (20 par défaut).
- `PORT` : port du serveur (5000 par défaut).
- `FLASK_DEBUG` : mode développement (1 par défaut).
- `SUMMARIZER_MODEL` : changer de modèle de résumé sans toucher au code.

## 10. Pourquoi Python pour le back-end ?

**Réponse courte :** Parce que tout l'écosystème IA (PyTorch, Transformers)
est en Python. Garder le web et l'IA dans le même langage simplifie tout.

**Si on creuse :** Le front-end, lui, est en HTML/CSS/JavaScript natif,
sans framework, car l'interface reste simple.

## 11. Est-ce que le code est versionné ?

**Réponse courte :** Oui, le projet est dans un dépôt Git.

**Si on creuse :** Un `.gitignore` évite de versionner `.venv`, `__pycache__`
et les fichiers temporaires.
