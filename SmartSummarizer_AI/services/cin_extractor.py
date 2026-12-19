# ============================================================================
# services/cin_extractor.py
# ----------------------------------------------------------------------------
# Rôle : extraire les données d'une Carte d'Identité Nationale (CIN) malgache
# à partir des photos du recto et/ou du verso, via le modèle multimodal Groq.
#
# Ce service est la logique métier issue du projet « cin-extractor », intégrée
# ici pour partager la même application Flask, le même .env et le même port.
#
#fonctionnalités :
#   1. encoding base64 des images
#   2. appel au modèle vision avec une consigne JSON stricte
#   3. correction du sexe déduit du numéro de CIN (règle métier)
# ============================================================================

import base64
import json
import os
import re

from groq import Groq

# Modèle multimodal (texte + image) utilisé pour l'OCR de la CIN.
# Surchargeable dans le .env avec CIN_GROQ_MODEL.
MODEL_NAME = os.getenv("CIN_GROQ_MODEL", "qwen/qwen3.8-27b")

# Liste des champs renvoyés à l'interface (ordre stable pour l'affichage).
CIN_FIELDS = (
    "nom",
    "prenoms",
    "date_naissance",
    "lieu_naissance",
    "sexe",
    "nationalite",
    "profession",
    "domicile",
    "numero_cin",
    "date_delivrance",
    "lieu_delivrance",
    "nom_pere",
    "nom_mere",
)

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

# Le client Groq est créé à la demande (et non à l'import) : l'application
# principale doit pouvoir démarrer même si aucune clé n'est encore configurée.
_client = None


def _get_client():
    """Renvoie le client Groq, en le créant au premier appel."""
    global _client

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "La clé GROQ_API_KEY est absente. Ajoutez-la dans le fichier .env."
        )

    if _client is None:
        _client = Groq(api_key=api_key)
    return _client


def encode_image(image_file):
    """Encode un fichier image envoyé par le formulaire en chaîne base64."""
    return base64.b64encode(image_file.read()).decode("utf-8")


def determine_sexe_from_cin(numero_cin):
    """Détermine le sexe à partir du numéro de CIN.

    Règle métier : le 6ème caractère indique le sexe.
      - 1, I ou L => Masculin
      - 2         => Féminin
    """
    if not numero_cin:
        return None

    # On garde lettres et chiffres, on retire espaces et tirets, et on passe
    # en majuscules pour traiter indifféremment 'l' et 'L'.
    cin_clean = re.sub(r"[\s\-]", "", str(numero_cin)).upper()
    if len(cin_clean) < 6:
        return None

    sixieme = cin_clean[5]  # index 5 = 6ème caractère
    if sixieme in ("1", "I", "L"):
        return "Masculin"
    if sixieme == "2":
        return "Féminin"
    return None


def _parse_json_response(text):
    """Nettoie et parse la réponse JSON du modèle (même entourée de ```)."""
    if not text:
        raise ValueError("Le modèle n'a renvoyé aucune réponse.")

    cleaned = text.strip()
    # Les modèles de raisonnement ajoutent parfois des balises de code Markdown.
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, re.DOTALL)
    if fence:
        cleaned = fence.group(1).strip()

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError("Le modèle n'a pas renvoyé un JSON valide.") from exc

    if not isinstance(data, dict):
        raise ValueError("Le modèle n'a pas renvoyé un objet JSON.")
    return data


def extract_cin_data(recto_file=None, verso_file=None):
    """Extrait les champs d'une CIN à partir des images recto et/ou verso.

    Retourne un dict avec toutes les clés de CIN_FIELDS ( valeurs `None` si
    absentes ). Lève une ValueError avec un message affichable si l'entrée
    ou la réponse est invalide.
    """
    has_recto = bool(recto_file and getattr(recto_file, "filename", ""))
    has_verso = bool(verso_file and getattr(verso_file, "filename", ""))

    if not has_recto and not has_verso:
        raise ValueError("Aucune image fournie.")

    # Message + images : le modèle reçoit une liste de contenus multimodaux.
    content = [{
        "type": "text",
        "text": "Voici les images de la CIN malagache. Extrais les données en JSON.",
    }]
    for image_file in (recto_file, verso_file):
        if image_file and getattr(image_file, "filename", ""):
            encoded = encode_image(image_file)
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{encoded}"},
            })

    response = _get_client().chat.completions.create(
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": content},
        ],
        model=MODEL_NAME,
        temperature=0.1,
        max_completion_tokens=1024,
        response_format={"type": "json_object"},
    )

    reply = response.choices[0].message.content
    data = _parse_json_response(reply)

    # La règle métier prévaut sur ce que l'IA a pu deviner pour le sexe.
    sexe_deduit = determine_sexe_from_cin(data.get("numero_cin"))
    if sexe_deduit:
        data["sexe"] = sexe_deduit

    # Garantit un schéma complet et stable pour l'interface.
    return {field: data.get(field) for field in CIN_FIELDS}
