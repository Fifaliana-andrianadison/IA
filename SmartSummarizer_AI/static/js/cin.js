// ============================================================================
// static/js/cin.js
// ----------------------------------------------------------------------------
// Interactivité de la page d'extraction CIN :
//   1. aperçu des photos recto/verso
//   2. appel à POST /cin/extract et remplissage du formulaire
//   3. copie, téléchargement TXT et validation des données corrigées
// ============================================================================

const CIN_FIELDS = [
    "nom", "prenoms", "date_naissance", "lieu_naissance", "sexe",
    "nationalite", "profession", "domicile", "numero_cin",
    "date_delivrance", "lieu_delivrance", "nom_pere", "nom_mere"
];

const rectoInput = document.getElementById("recto");
const versoInput = document.getElementById("verso");
const extractBtn = document.getElementById("extractBtn");
const extractBtnLabel = document.getElementById("extractBtnLabel");
const cinLoading = document.getElementById("cinLoading");
const cinError = document.getElementById("cinError");
const resultSection = document.getElementById("resultSection");

// ---------- 1) Aperçu des images ----------
function setupPreview(input, image) {
    if (!input || !image) return;
    input.addEventListener("change", () => {
        const file = input.files[0];
        if (!file) {
            image.hidden = true;
            image.removeAttribute("src");
            return;
        }
        const reader = new FileReader();
        reader.onload = event => {
            image.src = event.target.result;
            image.hidden = false;
        };
        reader.readAsDataURL(file);
    });
}
setupPreview(rectoInput, document.getElementById("previewRecto"));
setupPreview(versoInput, document.getElementById("previewVerso"));

// ---------- 2) Extraction ----------
function showCinError(message) {
    if (!cinError) return;
    cinError.textContent = message;
    cinError.hidden = false;
}

function clearCinError() {
    if (!cinError) return;
    cinError.textContent = "";
    cinError.hidden = true;
}

if (extractBtn) {
    extractBtn.addEventListener("click", async () => {
        const rectoFile = rectoInput && rectoInput.files[0];
        const versoFile = versoInput && versoInput.files[0];

        if (!rectoFile && !versoFile) {
            showCinError("Veuillez sélectionner au moins une image (recto ou verso).");
            return;
        }

        clearCinError();
        if (resultSection) resultSection.hidden = true;
        if (cinLoading) cinLoading.hidden = false;
        extractBtn.disabled = true;
        if (extractBtnLabel) {
            extractBtnLabel.innerHTML = '<svg class="icon icon-sm"><use href="#i-sparkles"/></svg> Analyse en cours...';
        }

        const formData = new FormData();
        if (rectoFile) formData.append("recto", rectoFile);
        if (versoFile) formData.append("verso", versoFile);

        try {
            const response = await fetch("/cin/extract", { method: "POST", body: formData });
            const data = await response.json();

            if (!response.ok || data.error) {
                throw new Error(data.error || "Erreur lors de l'extraction.");
            }

            CIN_FIELDS.forEach(field => {
                const input = document.getElementById(field);
                if (input) {
                    const value = data[field];
                    input.value = value === null || value === undefined ? "" : String(value);
                }
            });

            if (resultSection) {
                resultSection.hidden = false;
                resultSection.scrollIntoView({ behavior: "smooth", block: "start" });
            }
        } catch (error) {
            showCinError(error.message || "Erreur de connexion au serveur.");
        } finally {
            if (cinLoading) cinLoading.hidden = true;
            extractBtn.disabled = false;
            if (extractBtnLabel) {
                extractBtnLabel.innerHTML = '<svg class="icon icon-sm"><use href="#i-wand"/></svg> Extraire les données';
            }
        }
    });
}

// ---------- 3) Actions sur les données corrigées ----------
function collectCinData() {
    const result = {};
    CIN_FIELDS.forEach(field => {
        const input = document.getElementById(field);
        result[field] = input ? input.value.trim() : "";
    });
    return result;
}

const copyCinBtn = document.getElementById("copyCinBtn");
const copyCinLabel = document.getElementById("copyCinLabel");

if (copyCinBtn) {
    copyCinBtn.addEventListener("click", async () => {
        const text = JSON.stringify(collectCinData(), null, 2);
        try {
            await navigator.clipboard.writeText(text);
        } catch (_) {
            const area = document.createElement("textarea");
            area.value = text;
            document.body.appendChild(area);
            area.select();
            document.execCommand("copy");
            area.remove();
        }
        if (copyCinLabel) {
            copyCinLabel.textContent = "Copié !";
            setTimeout(() => { copyCinLabel.textContent = "Copier les données"; }, 1800);
        }
    });
}

const downloadCinBtn = document.getElementById("downloadCinBtn");

if (downloadCinBtn) {
    downloadCinBtn.addEventListener("click", () => {
        const labels = {
            nom: "Nom", prenoms: "Prénoms", date_naissance: "Date de naissance",
            lieu_naissance: "Lieu de naissance", sexe: "Sexe",
            nationalite: "Nationalité", profession: "Profession", domicile: "Domicile",
            numero_cin: "Numéro CIN", date_delivrance: "Date de délivrance",
            lieu_delivrance: "Lieu de délivrance", nom_pere: "Nom du père",
            nom_mere: "Nom de la mère"
        };
        const data = collectCinData();
        const lines = CIN_FIELDS.map(field => `${labels[field]} : ${data[field] || "-"}`);
        const blob = new Blob([lines.join("\n")], { type: "text/plain;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = "cin_extraite.txt";
        link.click();
        URL.revokeObjectURL(url);
    });
}

const validateCinBtn = document.getElementById("validateCinBtn");

if (validateCinBtn) {
    validateCinBtn.addEventListener("click", () => {
        const data = collectCinData();
        const filled = Object.values(data).filter(value => value).length;
        clearCinError();
        showCinInfo(`${filled} champ${filled > 1 ? "s" : ""} renseigné${filled > 1 ? "s" : ""} sur ${CIN_FIELDS.length}. Données prêtes à être utilisées.`);
    });
}

// Petit bandeau d'information (même style que l'alerte, mais neutre).
function showCinInfo(message) {
    if (!cinError) return;
    cinError.textContent = message;
    cinError.classList.add("cin-info");
    cinError.hidden = false;
    setTimeout(() => {
        cinError.classList.remove("cin-info");
        clearCinError();
    }, 3500);
}
