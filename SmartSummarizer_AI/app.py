# ============================================================================
# app.py — POINT D'ENTRÉE DE L'APPLICATION
# ----------------------------------------------------------------------------
# Rôle : créer le serveur web Flask, définir les routes (URL) et faire le lien
# entre le navigateur (interface HTML) et les services Python (lecture de
# document, résumé IA, synthèse vocale, rendu Markdown).
#
# Architecture générale :
#   navigateur  ->  Flask (app.py)  ->  services/*.py  ->  modèles IA
#   navigateur  <-  templates/index.html  <-  réponse HTTP
# ============================================================================

# --- Imports de la bibliothèque standard --------------------------------
import os  # pour lire les variables d'environnement et les chemins

# --- Imports des frameworks web ----------------------------------------
# Flask : micro-framework web.
#   Flask          -> l'application elle-même
#   render_template-> génère une page HTML à partir d'un template Jinja2
#   request        -> accès aux données envoyées par le navigateur (formulaire, JSON, fichiers)
#   jsonify        -> transforme un dictionnaire Python en réponse JSON
#   send_file      -> renvoie un fichier binaire (ici l'audio WAV)
from flask import Flask, render_template, request, jsonify, send_file

# secure_filename : nettoie le nom d'un fichier envoyé pour éviter les
# attaques de type « path traversal » (ex : ../../secret.txt).
from werkzeug.utils import secure_filename

# load_dotenv : charge les variables contenues dans le fichier .env
# (clé secrète, taille maximale d'upload, port...).
from dotenv import load_dotenv

# Charge le fichier .env AVANT d'importer les services : leurs constantes
# (GROQ_API_KEY, SUMMARIZER_MODEL, ...) sont lues au moment de l'import.
load_dotenv()

# --- Imports de nos propres services (la logique métier) ----------------
from services.document_reader import extract_text_from_file  # PDF/DOCX/TXT -> texte
from services.ai_summarizer import generate_summary           # texte -> résumé IA
from services.speech_service import synthesize_audio          # texte -> audio WAV
from services.markdown_renderer import (
    render_markdown_to_html,      # Markdown -> HTML (pour l'affichage formaté)
    strip_markdown_for_speech,     # Markdown -> texte brut (pour la voix)
)
from services.cin_extractor import extract_cin_data  # images CIN -> données JSON

# ============================================================================
# 1) CONFIGURATION DE L'APPLICATION
# ============================================================================

# Création de l'application Flask. __name__ permet à Flask de retrouver
# les dossiers templates/ et static/ à côté de ce fichier.
app = Flask(__name__)

# Clé secrète utilisée par Flask pour signer les cookies/sessions.
# On la lit dans le .env ; une valeur par défaut est fournie pour le développement.
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "change-this-secret-key")

# Taille maximale d'un fichier envoyé : MAX_UPLOAD_MB (en Mo) converti en octets.
# 20 Mo par défaut. Flask renverra une erreur 413 au-delà de cette limite.
app.config["MAX_CONTENT_LENGTH"] = int(os.getenv("MAX_UPLOAD_MB", "20")) * 1024 * 1024

# Extensions de fichiers acceptées par l'application.
ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}


# ============================================================================
# 2) FONCTIONS UTILITAIRES
# ============================================================================

def allowed_file(filename):
    """Vérifie que le fichier a bien une extension autorisée (pdf, docx, txt).

    On découpe sur le DERNIER point pour gérer les noms comme
    « compte-rendu.final.pdf » -> extension « pdf ».
    """
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ============================================================================
# 3) ROUTES (les URL de l'application)
# ============================================================================

# Route principale : GET affiche la page vide,
#                    POST traite le formulaire (fichier ou texte + réglages).
@app.route("/", methods=["GET", "POST"])
def index():
    # --- Valeurs par défaut envoyées au template ---
    summary = ""          # le résumé généré (texte Markdown)
    original_text = ""    # le texte source (fichier ou textarea)
    error = None          # message d'erreur à afficher
    percentage = 40       # longueur du résumé souhaitée (en %)
    filename = ""         # nom du fichier importé

    # Le traitement n'a lieu que si l'utilisateur a soumis le formulaire.
    if request.method == "POST":
        # Récupère le texte collé et le résumé éventuellement déjà présent.
        original_text = request.form.get("text", "").strip()
        summary = request.form.get("summary", "").strip()

        # Longueur demandée : on force la valeur dans l'intervalle [10, 80].
        try:
            percentage = int(request.form.get("percentage", 40))
            percentage = max(10, min(80, percentage))
        except (TypeError, ValueError):
            percentage = 40  # valeur invalide -> on retombe sur 40 %

        # Récupère le fichier envoyé (champ nommé « document » du formulaire).
        uploaded_file = request.files.get("document")

        try:
            # --- Cas 1 : un fichier a été importé ---
            if uploaded_file and uploaded_file.filename:
                filename = secure_filename(uploaded_file.filename)  # nettoie le nom
                if not allowed_file(filename):
                    raise ValueError(
                        "Format non pris en charge. Utilisez un fichier PDF, DOCX ou TXT."
                    )
                # Le lecteur choisit le bon parseur selon l'extension.
                original_text = extract_text_from_file(uploaded_file, filename)

            # --- Cas 2 : aucun texte disponible du tout ---
            if not original_text:
                raise ValueError(
                    "Veuillez sélectionner un document ou saisir un texte."
                )

            # --- Garde-fou : texte trop court pour un vrai résumé ---
            if len(original_text.split()) < 10:
                raise ValueError(
                    "Le texte est trop court. Ajoutez au moins quelques phrases."
                )

            # --- Appel au service de résumé IA ---
            summary = generate_summary(original_text, percentage)

        except Exception as exc:
            # Toute erreur (fichier illisible, modèle indisponible...) est
            # journalisée côté serveur et affichée proprement à l'utilisateur.
            app.logger.exception("Erreur pendant la génération du résumé")
            error = str(exc)

    # Renvoie la page HTML avec les résultats.
    # summary_html : le Markdown converti en HTML pour l'affichage formaté.
    return render_template(
        "index.html",
        summary=summary,
        summary_html=render_markdown_to_html(summary) if summary else "",
        original_text=original_text,
        percentage=percentage,
        filename=filename,
        error=error,
        active_page="summary",
    )


# Route appelée en JavaScript (fetch) pour générer la voix française.
@app.route("/generate-audio", methods=["POST"])
def generate_audio():
    try:
        # Le navigateur envoie du JSON : { "summary": "..." }.
        # silent=True évite une exception si le corps n'est pas du JSON.
        data = request.get_json(silent=True) or {}
        # « text » = texte source à résumer, « summary » = résumé généré.
        # Les deux clés sont acceptées pour garder le bouton du résumé existant.
        text = str(data.get("text") or data.get("summary") or "").strip()

        if not text:
            return jsonify({"error": "Aucun texte à lire."}), 400

        # On retire la syntaxe Markdown pour que la voix ne lise pas
        # « dièse », « astérisque », etc. Puis on synthétise en WAV.
        # Cela fonctionne aussi sur le texte source (sans Markdown).
        audio_buffer = synthesize_audio(strip_markdown_for_speech(text))

        # send_file renvoie le buffer mémoire comme un vrai fichier WAV.
        return send_file(
            audio_buffer,
            mimetype="audio/wav",
            as_attachment=False,              # lecture directe dans le navigateur
            download_name="resume_audio.wav",
        )
    except Exception:
        app.logger.exception("Erreur pendant la synthèse vocale")
        return jsonify({
            "error": "Impossible de générer l'audio. Vérifiez les modèles et les dépendances."
        }), 500


# ============================================================================
# 3bis) EXTRACTION CIN (projet « cin-extractor » intégré)
# ============================================================================

@app.route("/cin", methods=["GET"])
def cin_index():
    """Affiche la page d'extraction des CIN malgaches."""
    return render_template("cin.html", active_page="cin")


@app.route("/cin/extract", methods=["POST"])
def cin_extract():
    """Reçoit les photos recto/verso et renvoie les chards extraits en JSON."""
    try:
        data = extract_cin_data(
            request.files.get("recto"),
            request.files.get("verso"),
        )
        return jsonify(data)
    except ValueError as exc:
        # Erreurs « utilisateur » (image manquante, clé absente, JSON invalide).
        return jsonify({"error": str(exc)}), 400
    except Exception:
        app.logger.exception("Erreur pendant l'extraction CIN")
        return jsonify({
            "error": "Impossible d'extraire les données. Vérifiez la clé Groq et vos images."
        }), 500


# ============================================================================
# 4) GESTION DES ERREURS
# ============================================================================

# Erreur 413 : fichier trop volumineux (limite MAX_CONTENT_LENGTH).
@app.errorhandler(413)
def file_too_large(_error):
    # On réaffiche la page principale avec un message d'erreur lisible.
    return render_template(
        "index.html",
        summary="",
        summary_html="",
        original_text="",
        percentage=40,
        filename="",
        error=f"Le fichier dépasse la limite de {app.config['MAX_CONTENT_LENGTH'] // (1024 * 1024)} Mo.",
        active_page="summary",
    ), 413


# ============================================================================
# 5) LANCEMENT DU SERVEUR
# ============================================================================

# Ce bloc ne s'exécute que si le fichier est lancé directement
# (python app.py) et non importé par un autre module.
if __name__ == "__main__":
    # NOTE (Windows) : le rechargement automatique de Werkzeug lance
    # `serve_forever` dans un thread daemon. Lors d'un rechargement, ce thread
    # peut appeler select() sur un socket déjà fermé par le processus -> erreur
    # `OSError: [WinError 10038]` (bug connu de Werkzeug, pas de l'application).
    # On garde le débogueur interactif mais on désactive le rechargement auto :
    # redémarrez le serveur manuellement (Ctrl+C puis `python app.py`) après
    # une modification du code.
    app.run(
        host="127.0.0.1",  # accessible uniquement depuis la machine locale
        port=int(os.getenv("PORT", "5000")),  # port configurable via .env
        debug=os.getenv("FLASK_DEBUG", "1") == "1",  # mode débogage (sans rechargement)
        use_reloader=False,  # évite le WinError 10038 sur Windows
    )
