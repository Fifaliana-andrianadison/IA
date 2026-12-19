// ============================================================================
// static/js/main.js
// ----------------------------------------------------------------------------
// Rôle : toute l'interactivité de la page SmartSummarizer AI.
//
// Grandes parties :
//   1. Compteur de mots et réglage du pourcentage
//   2. Zone d'import par glisser-déposer
//   3. Écran de chargement (overlay + barre de progression)
//   4. Thème clair / sombre
//   5. Rendu Markdown du résumé (côté navigateur)
//   6. Mode « karaoké » : surlignage du mot prononcé pendant la lecture audio
//   7. Actions : copier, télécharger, lire à voix haute
//
// Aucune bibliothèque externe : JavaScript natif uniquement.
// ============================================================================

// ---------------------------------------------------------------------------
// 0) RÉFÉRENCES AUX ÉLÉMENTS HTML (récupérés une seule fois)
// ---------------------------------------------------------------------------
const sourceText = document.getElementById("sourceText");        // zone de texte source
const wordCount = document.getElementById("wordCount");          // compteur de mots
const percentage = document.getElementById("percentage");        // curseur de longueur
const percentageValue = document.getElementById("percentageValue"); // valeur affichée
const documentInput = document.getElementById("document");        // champ fichier
const fileName = document.getElementById("fileName");            // nom du fichier choisi
const uploadZone = document.querySelector(".upload-zone");        // zone de dépôt
const summaryForm = document.getElementById("summaryForm");       // formulaire principal
const generateBtn = document.getElementById("generateBtn");       // bouton « Générer »

// ---------------------------------------------------------------------------
// 1) COMPTEUR DE MOTS
// ---------------------------------------------------------------------------
function updateWordCount() {
    if (!sourceText || !wordCount) return;
    // trim() enlève les espaces en trop ; split(/\s+/) coupe sur tout espace.
    const count = sourceText.value.trim()
        ? sourceText.value.trim().split(/\s+/).length
        : 0;
    // Accorde « mot » / « mots ».
    wordCount.textContent = `${count} mot${count > 1 ? "s" : ""}`;
}

if (sourceText) {
    // Met à jour le compteur à chaque frappe, et une fois au chargement.
    sourceText.addEventListener("input", updateWordCount);
    updateWordCount();
}

// ---------------------------------------------------------------------------
// 2) RÉGLAGE DU POURCENTAGE (curseur + boutons prédéfinis)
// ---------------------------------------------------------------------------
if (percentage && percentageValue) {
    const updatePresets = () => {
        percentageValue.textContent = percentage.value;
        // Met en surbrillance le bouton prédéfini correspondant à la valeur.
        document.querySelectorAll(".preset").forEach(button => {
            button.classList.toggle("active", button.dataset.value === percentage.value);
        });
    };
    percentage.addEventListener("input", updatePresets);
    updatePresets();
}

// Boutons prédéfinis (20 %, 30 %, 40 %...) : ils modifient le curseur.
document.querySelectorAll(".preset").forEach(button => {
    button.addEventListener("click", () => {
        if (!percentage) return;
        percentage.value = button.dataset.value;
        // On simule un événement « input » pour déclencher updatePresets().
        percentage.dispatchEvent(new Event("input"));
    });
});

// ---------------------------------------------------------------------------
// 3) IMPORT DE FICHIER (choix classique + glisser-déposer)
// ---------------------------------------------------------------------------

// Affiche le nom du fichier sélectionné.
if (documentInput && fileName) {
    documentInput.addEventListener("change", () => {
        fileName.textContent = documentInput.files.length
            ? `Fichier sélectionné : ${documentInput.files[0].name}`
            : "Aucun fichier sélectionné";
    });
}

// Glisser-déposer : on empêche le comportement par défaut du navigateur
// (qui ouvrirait le fichier dans un nouvel onglet) et on gère le style.
if (uploadZone && documentInput) {
    ["dragenter", "dragover"].forEach(eventName => {
        uploadZone.addEventListener(eventName, event => {
            event.preventDefault();
            uploadZone.classList.add("dragover"); // style visuel pendant le survol
        });
    });
    ["dragleave", "drop"].forEach(eventName => {
        uploadZone.addEventListener(eventName, event => {
            event.preventDefault();
            uploadZone.classList.remove("dragover");
        });
    });
    // Au dépôt : on injecte le fichier dans l'input puis on déclenche « change ».
    uploadZone.addEventListener("drop", event => {
        if (event.dataTransfer.files.length) {
            documentInput.files = event.dataTransfer.files;
            documentInput.dispatchEvent(new Event("change"));
        }
    });
}

// ---------------------------------------------------------------------------
// 4) ÉCRAN DE CHARGEMENT
// ---------------------------------------------------------------------------
const loadingOverlay = document.getElementById("loadingOverlay");
const loadingMessage = document.getElementById("loadingMessage");
const loadingTimer = document.getElementById("loadingTimer");
const progressBar = document.getElementById("progressBar");

const generateBtnLabel = document.getElementById("generateBtnLabel");
let loadingInterval = null; // identifiant du setInterval
let loadingStart = 0;       // horodatage du début

// Messages affichés selon le temps écoulé (en secondes).
const LOADING_STEPS = [
    { after: 0, message: "Chargement du modèle IA et analyse de votre document." },
    { after: 15, message: "Analyse du document et préparation des passages…" },
    { after: 45, message: "Rédaction du résumé par l'IA… cela peut prendre plusieurs minutes sur CPU." },
    { after: 180, message: "Encore un peu de patience : le modèle traite votre texte…" }
];

function stopLoading() {
    if (loadingInterval) {
        clearInterval(loadingInterval);
        loadingInterval = null;
    }
    if (loadingOverlay) loadingOverlay.hidden = true;
    // Restaure le libellé du bouton.
    if (generateBtnLabel) {
        generateBtnLabel.innerHTML = '<svg class="icon icon-sm"><use href="#i-wand"/></svg> Générer le résumé';
    }
}

function startLoading() {
    if (!loadingOverlay) return;

    loadingStart = Date.now();
    loadingOverlay.hidden = false;
    if (progressBar) progressBar.style.width = "0%";
    if (loadingMessage) loadingMessage.textContent = LOADING_STEPS[0].message;
    if (loadingTimer) loadingTimer.textContent = "Temps écoulé : 0 s";

    // Mise à jour toutes les 500 ms.
    loadingInterval = setInterval(() => {
        const elapsed = (Date.now() - loadingStart) / 1000;

        // Progression indicative : rapide au début, asymptotique vers 95 %.
        // Formule : 100 * (1 - e^(-t/70)) : elle ne dépasse jamais 95 % tant
        // que la réponse réelle du serveur n'est pas arrivée.
        if (progressBar) {
            const progress = Math.min(95, 100 * (1 - Math.exp(-elapsed / 70)));
            progressBar.style.width = `${progress.toFixed(1)}%`;
        }

        // Chronomètre au format « X min YY s ».
        if (loadingTimer) {
            const minutes = Math.floor(elapsed / 60);
            const seconds = Math.floor(elapsed % 60);
            loadingTimer.textContent = minutes > 0
                ? `Temps écoulé : ${minutes} min ${String(seconds).padStart(2, "0")} s`
                : `Temps écoulé : ${seconds} s`;
        }

        // Choisit le dernier message dont le seuil est atteint.
        if (loadingMessage) {
            const step = [...LOADING_STEPS].reverse().find(item => elapsed >= item.after);
            if (step && loadingMessage.textContent !== step.message) {
                loadingMessage.textContent = step.message;
            }
        }
    }, 500);
}

// Au moment de l'envoi du formulaire : désactive le bouton et lance l'overlay.
if (summaryForm && generateBtn) {
    summaryForm.addEventListener("submit", () => {
        if (generateBtn.disabled) return; // évite les doubles soumissions
        generateBtn.disabled = true;
        if (generateBtnLabel) {
            generateBtnLabel.innerHTML = '<svg class="icon icon-sm"><use href="#i-sparkles"/></svg> Génération en cours...';
        }
        startLoading();
    });
}

// ---------------------------------------------------------------------------
// 5) THÈME CLAIR / SOMBRE
//    Déplacé dans static/js/common.js (partagé avec la page CIN).
// ---------------------------------------------------------------------------

// Retour via le bouton « précédent » : la page peut être restaurée en cache.
// Dans ce cas, on s'assure que l'écran de chargement est bien retiré.
window.addEventListener("pageshow", event => {
    if (event.persisted) stopLoading();
});

// ---------------------------------------------------------------------------
// 6) RÉSUMÉ : RÉFÉRENCES ET RENDU MARKDOWN
// ---------------------------------------------------------------------------
const summaryText = document.getElementById("summaryText");           // textarea éditable
const summaryFormatted = document.getElementById("summaryFormatted"); // aperçu HTML
const karaokeStatus = document.getElementById("karaokeStatus");       // statut karaoké
const copyBtn = document.getElementById("copyBtn");
const copyBtnLabel = document.getElementById("copyBtnLabel");
const downloadBtn = document.getElementById("downloadBtn");
const readSummaryBtn = document.getElementById("readSummaryBtn");
const summaryAudio = document.getElementById("summaryAudio");
const audioLoading = document.getElementById("audioLoading");
const audioError = document.getElementById("audioError");
let currentAudioUrl = null; // URL temporaire du dernier audio (à libérer)

// ---------- Rendu Markdown du résumé formaté ----------

// Échappe les caractères HTML spéciaux (protection contre l'injection).
function escapeHtml(text) {
    return text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}

// Applique code inline, gras et italique sur une ligne de texte.
function inlineFormat(text) {
    return escapeHtml(text)
        .replace(/`([^`]+)`/g, "<code>$1</code>")
        .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
        .replace(/\*([^*]+)\*/g, "<em>$1</em>");
}

// Version navigateur du convertisseur Markdown -> HTML
// (l'équivalent de services/markdown_renderer.py côté Python).
function renderMarkdownToHtml(text) {
    if (!text || !text.trim()) return "";

    const lines = text.split(/\r?\n/);
    const parts = [];
    const hasTitle = lines.some(line => /^#\s+/.test(line.trim()));
    if (!hasTitle) {
        parts.push('<h1 class="summary-title">Résumé – SmartSummarizer AI</h1>');
    }

    let listType = null; // "ul" ou "ol" si une liste est ouverte
    let paragraph = [];  // lignes du paragraphe en cours

    const closeParagraph = () => {
        if (paragraph.length) {
            parts.push(`<p>${inlineFormat(paragraph.join(" "))}</p>`);
            paragraph = [];
        }
    };
    const closeList = () => {
        if (listType) {
            parts.push(`</${listType}>`);
            listType = null;
        }
    };
    const openList = type => {
        if (listType !== type) {
            closeList();
            parts.push(`<${type}>`);
            listType = type;
        }
    };

    let i = 0;
    while (i < lines.length) {
        const stripped = lines[i].trim();

        // Bloc de code ```langage ... ```
        if (stripped.startsWith("```")) {
            closeParagraph();
            closeList();
            const language = (stripped.slice(3).trim() || "texte").replace(/[^A-Za-z0-9_+-]/g, "") || "texte";
            i += 1;
            const codeLines = [];
            while (i < lines.length && !lines[i].trim().startsWith("```")) {
                codeLines.push(lines[i]);
                i += 1;
            }
            i += 1;
            parts.push(
                `<div class="code-block"><div class="code-header"><span>${escapeHtml(language)}</span>` +
                `<button type="button" class="code-copy-btn"><svg class="icon icon-xs"><use href="#i-copy"/></svg> <span class="code-copy-label">Copier</span></button></div>` +
                `<pre><code>${escapeHtml(codeLines.join("\n"))}</code></pre></div>`
            );
            continue;
        }

        // Ligne vide : fin de bloc.
        if (!stripped) {
            closeParagraph();
            closeList();
            i += 1;
            continue;
        }

        // Titre # / ## / ###
        const heading = stripped.match(/^(#{1,3})\s+(.*)$/);
        if (heading) {
            closeParagraph();
            closeList();
            const level = heading[1].length;
            const cssClass = level === 1 ? ' class="summary-title"' : "";
            parts.push(`<h${level}${cssClass}>${inlineFormat(heading[2].trim())}</h${level}>`);
            i += 1;
            continue;
        }

        // Puce - / * / •
        const bullet = stripped.match(/^[-*•]\s+(.*)$/);
        if (bullet) {
            closeParagraph();
            openList("ul");
            parts.push(`<li>${inlineFormat(bullet[1].trim())}</li>`);
            i += 1;
            continue;
        }

        // Liste numérotée 1. / 1)
        const numbered = stripped.match(/^\d+[.)]\s+(.*)$/);
        if (numbered) {
            closeParagraph();
            openList("ol");
            parts.push(`<li>${inlineFormat(numbered[1].trim())}</li>`);
            i += 1;
            continue;
        }

        // Texte normal : on l'ajoute au paragraphe courant.
        closeList();
        paragraph.push(stripped);
        i += 1;
    }

    closeParagraph();
    closeList();
    return parts.join("\n");
}

// ---------- Karaoké : surlignage du mot prononcé pendant la lecture ----------
let karaokeWords = [];        // éléments <span> de chaque mot
let karaokeCumulative = [];   // poids cumulés (pour retrouver un mot par sa position)
let karaokeTotalWeight = 0;   // poids total du résumé
let karaokeLastIndex = -1;    // dernier mot mis en surbrillance
let karaokeRafId = null;      // identifiant de l'animation requestAnimationFrame

// Entoure chaque mot du conteneur d'un <span class="karaoke-word">.
function wrapWordsIn(container) {
    // TreeWalker : parcourt uniquement les nœuds de texte du DOM.
    const walker = document.createTreeWalker(container, NodeFilter.SHOW_TEXT, {
        acceptNode(node) {
            if (!node.nodeValue.trim()) return NodeFilter.FILTER_REJECT; // texte vide
            if (node.parentElement.closest(".code-header")) return NodeFilter.FILTER_REJECT; // boutons
            return NodeFilter.FILTER_ACCEPT;
        }
    });

    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);

    nodes.forEach(node => {
        const fragment = document.createDocumentFragment();
        // split avec capture : garde les espaces entre les mots.
        node.nodeValue.split(/(\s+)/).forEach(part => {
            if (!part) return;
            if (/^\s+$/.test(part)) {
                fragment.appendChild(document.createTextNode(part)); // espace inchangé
            } else {
                const span = document.createElement("span");
                span.className = "karaoke-word";
                span.textContent = part;
                fragment.appendChild(span);
            }
        });
        node.parentNode.replaceChild(fragment, node);
    });
}

// Poids approximatif d'un mot : les mots longs et les fins de phrase
// durent plus longtemps à l'oral.
function wordWeight(word) {
    const letters = word.replace(/[^\p{L}\p{N}]/gu, "").length;
    let weight = Math.max(1, letters);
    if (/[.!?…]$/.test(word)) weight += 4;       // pause longue
    else if (/[,;:]$/.test(word)) weight += 2;   // pause courte
    return weight;
}

// Calcule les poids cumulés de tous les mots.
function buildKaraokeWords() {
    karaokeWords = summaryFormatted
        ? Array.from(summaryFormatted.querySelectorAll(".karaoke-word"))
        : [];
    karaokeCumulative = [];
    karaokeTotalWeight = 0;
    karaokeWords.forEach(word => {
        karaokeTotalWeight += wordWeight(word.textContent);
        karaokeCumulative.push(karaokeTotalWeight);
    });
    karaokeLastIndex = -1;
}

// Recherche dichotomique : trouve l'index du mot correspondant à un poids donné.
// Complexité O(log n), plus rapide qu'un parcours complet à chaque image.
function findWordIndex(targetWeight) {
    let low = 0;
    let high = karaokeCumulative.length - 1;
    while (low < high) {
        const mid = Math.floor((low + high) / 2);
        if (karaokeCumulative[mid] > targetWeight) high = mid;
        else low = mid + 1;
    }
    return low;
}

function clearKaraokeHighlights() {
    karaokeWords.forEach(word => word.classList.remove("active", "spoken"));
    karaokeLastIndex = -1;
    if (karaokeStatus) karaokeStatus.hidden = true;
}

// Met à jour le surlignage en fonction de la position de lecture audio.
function updateKaraoke() {
    if (!summaryAudio || !karaokeWords.length) return;
    const duration = summaryAudio.duration;
    if (!duration || !Number.isFinite(duration) || duration <= 0) return;

    // Avancement dans l'audio entre 0 et 1.
    const progress = Math.min(1, Math.max(0, summaryAudio.currentTime / duration));
    const index = Math.min(
        karaokeWords.length - 1,
        findWordIndex(progress * karaokeTotalWeight)
    );
    if (index === karaokeLastIndex) return; // rien de nouveau

    // Met à jour uniquement les mots entre l'ancien et le nouvel index.
    const start = karaokeLastIndex === -1 ? 0 : Math.min(karaokeLastIndex, index);
    const end = karaokeLastIndex === -1 ? karaokeWords.length - 1 : Math.max(karaokeLastIndex, index);
    for (let i = start; i <= end; i += 1) {
        karaokeWords[i].classList.toggle("active", i === index); // mot en cours
        karaokeWords[i].classList.toggle("spoken", i < index);   // mots déjà lus
    }
    karaokeLastIndex = index;

    if (karaokeStatus) {
        karaokeStatus.hidden = false;
        karaokeStatus.textContent = `Karaoké : mot ${index + 1} / ${karaokeWords.length}`;
    }

    // Fait défiler la page si le mot actif sort de l'écran.
    const active = karaokeWords[index];
    const rect = active.getBoundingClientRect();
    if (rect.top < 120 || rect.bottom > window.innerHeight - 120) {
        active.scrollIntoView({ block: "center", behavior: "smooth" });
    }
}

// Boucle d'animation : se répète tant que l'audio joue.
function karaokeLoop() {
    updateKaraoke();
    if (summaryAudio && !summaryAudio.paused && !summaryAudio.ended) {
        karaokeRafId = requestAnimationFrame(karaokeLoop);
    } else {
        karaokeRafId = null;
    }
}

function startKaraoke() {
    if (!summaryFormatted || !karaokeWords.length) return;
    if (karaokeRafId) cancelAnimationFrame(karaokeRafId);
    karaokeRafId = requestAnimationFrame(karaokeLoop);
}

function stopKaraokeLoop() {
    if (karaokeRafId) {
        cancelAnimationFrame(karaokeRafId);
        karaokeRafId = null;
    }
}

// Régénère l'aperçu formaté à partir du textarea, puis prépare le karaoké.
function refreshFormattedSummary() {
    if (!summaryFormatted || !summaryText) return;
    stopKaraokeLoop();
    clearKaraokeHighlights();
    summaryFormatted.innerHTML = renderMarkdownToHtml(summaryText.value);
    wrapWordsIn(summaryFormatted);
    buildKaraokeWords();
}

if (summaryFormatted && summaryText) {
    refreshFormattedSummary();

    // Quand l'utilisateur modifie le résumé : pause audio + mise à jour
    // différée (250 ms) pour ne pas re-rendre à chaque frappe.
    let editTimer = null;
    summaryText.addEventListener("input", () => {
        if (summaryAudio && !summaryAudio.paused) summaryAudio.pause();
        clearTimeout(editTimer);
        editTimer = setTimeout(refreshFormattedSummary, 250);
    });

    // Boutons « Copier » des blocs de code
    summaryFormatted.addEventListener("click", async event => {
        const button = event.target.closest(".code-copy-btn");
        if (!button) return;
        const code = button.closest(".code-block")?.querySelector("pre code");
        const label = button.querySelector(".code-copy-label");
        if (!code || !label) return;
        try {
            await navigator.clipboard.writeText(code.innerText);
            label.textContent = "Copié !";
            setTimeout(() => { label.textContent = "Copier"; }, 1800);
        } catch {}
    });
}

// ---------------------------------------------------------------------------
// 7) ÉVÉNEMENTS AUDIO DU KARAOKÉ
// ---------------------------------------------------------------------------
if (summaryAudio && summaryFormatted) {
    // Lecture démarrée -> lance la boucle.
    summaryAudio.addEventListener("playing", startKaraoke);

    // Pause -> arrête la boucle.
    summaryAudio.addEventListener("pause", () => {
        stopKaraokeLoop();
        karaokeWords.forEach(word => word.classList.remove("active"));
        karaokeLastIndex = -1;
    });

    // Déplacement dans la piste -> recalcule tout.
    summaryAudio.addEventListener("seeked", () => {
        karaokeLastIndex = -1;
        karaokeWords.forEach(word => word.classList.remove("active", "spoken"));
        updateKaraoke();
    });

    // Fin de lecture -> tout marquer comme lu, puis nettoyer après 2,5 s.
    summaryAudio.addEventListener("ended", () => {
        stopKaraokeLoop();
        karaokeWords.forEach(word => {
            word.classList.remove("active");
            word.classList.add("spoken");
        });
        karaokeLastIndex = karaokeWords.length - 1;
        if (karaokeStatus) {
            karaokeStatus.hidden = false;
            karaokeStatus.textContent = "Lecture karaoké terminée.";
        }
        setTimeout(() => {
            if (summaryAudio.ended) clearKaraokeHighlights();
        }, 2500);
    });
}

// ---------------------------------------------------------------------------
// 8) COPIER LE RÉSUMÉ
// ---------------------------------------------------------------------------
if (copyBtn && summaryText && copyBtnLabel) {
    copyBtn.addEventListener("click", async () => {
        try {
            // API moderne du presse-papiers.
            await navigator.clipboard.writeText(summaryText.value);
            copyBtnLabel.textContent = "Copié !";
            setTimeout(() => { copyBtnLabel.textContent = "Copier le résumé"; }, 1800);
        } catch {
            // Solution de secours si l'API n'est pas disponible.
            summaryText.select();
            document.execCommand("copy");
        }
    });
}

// ---------------------------------------------------------------------------
// 9) TÉLÉCHARGER LE RÉSUMÉ EN TXT
// ---------------------------------------------------------------------------
if (downloadBtn && summaryText) {
    downloadBtn.addEventListener("click", () => {
        // Crée un fichier en mémoire, puis simule un clic sur un lien de téléchargement.
        const blob = new Blob([summaryText.value], { type: "text/plain;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = "resume_smart_summarizer.txt";
        link.click();
        URL.revokeObjectURL(url); // libère la mémoire
    });
}

// ---------------------------------------------------------------------------
// 10) LIRE LE RÉSUMÉ À VOIX HAUTE
// ---------------------------------------------------------------------------
if (readSummaryBtn && summaryText && summaryAudio) {
    readSummaryBtn.addEventListener("click", async () => {
        const summary = summaryText.value.trim();
        audioError.textContent = "";

        if (!summary) {
            audioError.textContent = "Aucun résumé à lire.";
            return;
        }

        try {
            // On évite que les deux lectures se superposent.
            if (sourceAudio && !sourceAudio.paused) sourceAudio.pause();

            // État « chargement » : bouton désactivé, message affiché.
            readSummaryBtn.disabled = true;
            audioLoading.hidden = false;
            summaryAudio.hidden = true;

            // Appel de la route Flask /generate-audio avec le résumé en JSON.
            const response = await fetch("/generate-audio", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ summary })
            });

            // En cas d'erreur serveur, on récupère le message JSON.
            if (!response.ok) {
                let message = "Une erreur est survenue pendant la génération audio.";
                try {
                    const data = await response.json();
                    message = data.error || message;
                } catch {}
                throw new Error(message);
            }

            // La réponse est un fichier WAV binaire -> on en fait une URL lisible.
            const audioBlob = await response.blob();
            if (currentAudioUrl) URL.revokeObjectURL(currentAudioUrl); // libère l'ancien audio
            currentAudioUrl = URL.createObjectURL(audioBlob);
            summaryAudio.src = currentAudioUrl;
            summaryAudio.hidden = false;
            await summaryAudio.play(); // lecture automatique
        } catch (error) {
            audioError.textContent = error.message;
        } finally {
            // Quoi qu'il arrive, on réactive l'interface.
            readSummaryBtn.disabled = false;
            audioLoading.hidden = true;
        }
    });
}

// ---------------------------------------------------------------------------
// 11) LIRE LE TEXTE SOURCE À VOIX HAUTE (avant même de générer un résumé)
// ---------------------------------------------------------------------------
const readSourceBtn = document.getElementById("readSourceBtn");
const sourceAudio = document.getElementById("sourceAudio");
const sourceAudioLoading = document.getElementById("sourceAudioLoading");
const sourceAudioError = document.getElementById("sourceAudioError");
let sourceAudioUrl = null; // URL temporaire du dernier audio source (à libérer)

if (readSourceBtn && sourceAudio && sourceText) {
    readSourceBtn.addEventListener("click", async () => {
        const text = sourceText.value.trim();
        sourceAudioError.textContent = "";

        if (!text) {
            sourceAudioError.textContent = "Aucun texte à lire. Importez un document ou collez un texte.";
            return;
        }

        try {
            // On évite que les deux lectures se superposent.
            if (summaryAudio && !summaryAudio.paused) summaryAudio.pause();

            readSourceBtn.disabled = true;
            sourceAudioLoading.hidden = false;
            sourceAudio.hidden = true;

            if (sourceAudioUrl) {
                URL.revokeObjectURL(sourceAudioUrl);
                sourceAudioUrl = null;
            }

            // Même route que pour le résumé : clé « text » = texte source.
            const response = await fetch("/generate-audio", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ text })
            });

            if (!response.ok) {
                let message = "Une erreur est survenue pendant la génération audio.";
                try {
                    const data = await response.json();
                    message = data.error || message;
                } catch {}
                throw new Error(message);
            }

            const audioBlob = await response.blob();
            sourceAudioUrl = URL.createObjectURL(audioBlob);
            sourceAudio.src = sourceAudioUrl;
            sourceAudio.hidden = false;
            await sourceAudio.play(); // lecture automatique
        } catch (error) {
            sourceAudioError.textContent = error.message;
        } finally {
            readSourceBtn.disabled = false;
            sourceAudioLoading.hidden = true;
        }
    });
}
