import os
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

from services.document_reader import extract_text_from_file
from services.ai_summarizer import generate_summary
from services.speech_service import synthesize_audio
from services.markdown_renderer import render_markdown_to_html, strip_markdown_for_speech

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "change-this-secret-key")
app.config["MAX_CONTENT_LENGTH"] = int(os.getenv("MAX_UPLOAD_MB", "20")) * 1024 * 1024

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/", methods=["GET", "POST"])
def index():
    summary = ""
    original_text = ""
    error = None
    percentage = 40
    filename = ""

    if request.method == "POST":
        original_text = request.form.get("text", "").strip()
        summary = request.form.get("summary", "").strip()

        try:
            percentage = int(request.form.get("percentage", 40))
            percentage = max(10, min(80, percentage))
        except (TypeError, ValueError):
            percentage = 40

        uploaded_file = request.files.get("document")

        try:
            if uploaded_file and uploaded_file.filename:
                filename = secure_filename(uploaded_file.filename)
                if not allowed_file(filename):
                    raise ValueError("Format non pris en charge. Utilisez un fichier PDF, DOCX ou TXT.")
                original_text = extract_text_from_file(uploaded_file, filename)

            if not original_text:
                raise ValueError("Veuillez sélectionner un document ou saisir un texte.")

            if len(original_text.split()) < 10:
                raise ValueError("Le texte est trop court. Ajoutez au moins quelques phrases.")

            summary = generate_summary(original_text, percentage)

        except Exception as exc:
            app.logger.exception("Erreur pendant la génération du résumé")
            error = str(exc)

    return render_template(
        "index.html",
        summary=summary,
        summary_html=render_markdown_to_html(summary) if summary else "",
        original_text=original_text,
        percentage=percentage,
        filename=filename,
        error=error,
    )


@app.route("/generate-audio", methods=["POST"])
def generate_audio():
    try:
        data = request.get_json(silent=True) or {}
        summary = str(data.get("summary", "")).strip()

        if not summary:
            return jsonify({"error": "Aucun résumé à lire."}), 400

        audio_buffer = synthesize_audio(strip_markdown_for_speech(summary))
        return send_file(
            audio_buffer,
            mimetype="audio/wav",
            as_attachment=False,
            download_name="resume_audio.wav",
        )
    except Exception:
        app.logger.exception("Erreur pendant la synthèse vocale")
        return jsonify({
            "error": "Impossible de générer l'audio. Vérifiez les modèles et les dépendances."
        }), 500


@app.errorhandler(413)
def file_too_large(_error):
    return render_template(
        "index.html",
        summary="",
        summary_html="",
        original_text="",
        percentage=40,
        filename="",
        error=f"Le fichier dépasse la limite de {app.config['MAX_CONTENT_LENGTH'] // (1024 * 1024)} Mo.",
    ), 413


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=int(os.getenv("PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "1") == "1",
    )
