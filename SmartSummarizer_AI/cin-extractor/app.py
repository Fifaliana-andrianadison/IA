import os
import base64
import json
import re
from flask import Flask, render_template, request, jsonify
from groq import Groq
from dotenv import load_dotenv

# Charger les variables d'environnement (.env)
load_dotenv()

app = Flask(__name__)

# Initialisation du client Groq
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

SYSTEM_PROMPT = """
Tu es un expert en extraction de données OCR pour les Cartes d'Identité Nationales (CIN) de Madagascar.
Analyse les images fournies (Recto et/ou Verso) et extrais les informations suivantes.

Les champs typiques d'une CIN Malagasy (Recto) incluent souvent :
- Nom (Anarana)
- Prénoms (Fanampin'anarana)
- Date de naissance (Daty nahaterahana)
- Lieu de naissance (Toerana nahaterahana)
- Sexe (Lahy/Vavy)
- Nationalité (Zom-pirenena)
- Profession (Asa)
- Domicile (Fonenana)
- Numéro de CIN
- Date de délivrance
- Lieu de délivrance

Le Verso peut contenir des informations sur la filiation (Nom du père, Nom de la mère) ou l'adresse.

Réponds UNIQUEMENT avec un objet JSON valide. Ne mets pas de texte avant ou après le JSON.
Si une information est illisible ou absente, mets `null` pour ce champ.

Format JSON attendu :
{
  "nom": "",
  "prenoms": "",
  "date_naissance": "",
  "lieu_naissance": "",
  "sexe": "",
  "nationalite": "",
  "profession": "",
  "domicile": "",
  "numero_cin": "",
  "date_delivrance": "",
  "lieu_delivrance": "",
  "nom_pere": "",
  "nom_mere": ""
}
"""


def encode_image(image_file):
    """Encode le fichier image en chaîne base64."""
    return base64.b64encode(image_file.read()).decode('utf-8')


def determine_sexe_from_cin(numero_cin):
    """
    Détermine le sexe à partir du numéro de CIN.
    Règle : le 6ème caractère indique le sexe.
      - 1, I ou L => Masculin
      - 2 => Féminin
    """
    if not numero_cin:
        print(" Aucun numéro de CIN détecté pour appliquer la règle du sexe.")
        return None

    # Nettoyage : on garde les lettres et les chiffres, on supprime espaces et tirets.
    # On convertit en majuscule pour gérer les minuscules (ex: 'l' devient 'L').
    cin_clean = re.sub(r"[\s\-]", "", str(numero_cin)).upper()

    print(f" Analyse du CIN brut : '{numero_cin}' -> Nettoyé : '{cin_clean}'")

    if len(cin_clean) < 6:
        print(f"Le numéro de CIN est trop court ({len(cin_clean)} caractères).")
        return None

    sixieme = cin_clean[5]  # index 5 = 6ème caractère
    print(f" Le 6ème caractère est : '{sixieme}'")

    if sixieme in ["1", "I", "L"]:
        return "Masculin"
    elif sixieme == "2":
        return "Féminin"

    print(f" Le 6ème caractère ('{sixieme}') ne correspond ni à 1/I/L ni à 2.")
    return None


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/extract', methods=['POST'])
def extract():
    if 'recto' not in request.files and 'verso' not in request.files:
        return jsonify({"error": "Aucune image fournie"}), 400

    recto = request.files.get('recto')
    verso = request.files.get('verso')

    # Construction du message multimodal
    content = [{"type": "text", "text": "Voici les images de la CIN malgache. Extrais les données en JSON."}]

    if recto and recto.filename != '':
        base64_image = encode_image(recto)
        content.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
        })

    if verso and verso.filename != '':
        base64_image = encode_image(verso)
        content.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
        })

    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": content}
            ],
            model="qwen/qwen3.8-27b",  # Modèle multimodal supporté par Groq
            temperature=0.1,
            max_completion_tokens=1024,
            response_format={"type": "json_object"}
        )

        response_text = chat_completion.choices[0].message.content
        data = json.loads(response_text)

        # === APPLICATION DE LA RÈGLE MÉTIER SUR LE SEXE ===
        # On écrase la valeur renvoyée par l'IA par celle déduite du numéro de CIN.
        sexe_deduit = determine_sexe_from_cin(data.get("numero_cin"))
        if sexe_deduit:
            data["sexe"] = sexe_deduit

        return jsonify(data)

    except Exception as e:
        print(f"Erreur API : {e}")
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, port=5000)