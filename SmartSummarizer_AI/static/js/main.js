const sourceText = document.getElementById("sourceText");
const wordCount = document.getElementById("wordCount");
const percentage = document.getElementById("percentage");
const percentageValue = document.getElementById("percentageValue");
const documentInput = document.getElementById("document");
const fileName = document.getElementById("fileName");
const uploadZone = document.querySelector(".upload-zone");
const summaryForm = document.getElementById("summaryForm");
const generateBtn = document.getElementById("generateBtn");

function updateWordCount() {
    if (!sourceText || !wordCount) return;
    const count = sourceText.value.trim()
        ? sourceText.value.trim().split(/\s+/).length
        : 0;
    wordCount.textContent = `${count} mot${count > 1 ? "s" : ""}`;
}

if (sourceText) {
    sourceText.addEventListener("input", updateWordCount);
    updateWordCount();
}

if (percentage && percentageValue) {
    const updatePresets = () => {
        percentageValue.textContent = percentage.value;
        document.querySelectorAll(".preset").forEach(button => {
            button.classList.toggle("active", button.dataset.value === percentage.value);
        });
    };
    percentage.addEventListener("input", updatePresets);
    updatePresets();
}

document.querySelectorAll(".preset").forEach(button => {
    button.addEventListener("click", () => {
        if (!percentage) return;
        percentage.value = button.dataset.value;
        percentage.dispatchEvent(new Event("input"));
    });
});

if (documentInput && fileName) {
    documentInput.addEventListener("change", () => {
        fileName.textContent = documentInput.files.length
            ? `Fichier sélectionné : ${documentInput.files[0].name}`
            : "Aucun fichier sélectionné";
    });
}

if (uploadZone && documentInput) {
    ["dragenter", "dragover"].forEach(eventName => {
        uploadZone.addEventListener(eventName, event => {
            event.preventDefault();
            uploadZone.classList.add("dragover");
        });
    });
    ["dragleave", "drop"].forEach(eventName => {
        uploadZone.addEventListener(eventName, event => {
            event.preventDefault();
            uploadZone.classList.remove("dragover");
        });
    });
    uploadZone.addEventListener("drop", event => {
        if (event.dataTransfer.files.length) {
            documentInput.files = event.dataTransfer.files;
            documentInput.dispatchEvent(new Event("change"));
        }
    });
}

const loadingOverlay = document.getElementById("loadingOverlay");
const loadingMessage = document.getElementById("loadingMessage");
const loadingTimer = document.getElementById("loadingTimer");
const progressBar = document.getElementById("progressBar");

const generateBtnLabel = document.getElementById("generateBtnLabel");
let loadingInterval = null;
let loadingStart = 0;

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

    loadingInterval = setInterval(() => {
        const elapsed = (Date.now() - loadingStart) / 1000;

        // Progression indicative : rapide au début, asymptotique vers 95 %.
        if (progressBar) {
            const progress = Math.min(95, 100 * (1 - Math.exp(-elapsed / 70)));
            progressBar.style.width = `${progress.toFixed(1)}%`;
        }

        if (loadingTimer) {
            const minutes = Math.floor(elapsed / 60);
            const seconds = Math.floor(elapsed % 60);
            loadingTimer.textContent = minutes > 0
                ? `Temps écoulé : ${minutes} min ${String(seconds).padStart(2, "0")} s`
                : `Temps écoulé : ${seconds} s`;
        }

        if (loadingMessage) {
            const step = [...LOADING_STEPS].reverse().find(item => elapsed >= item.after);
            if (step && loadingMessage.textContent !== step.message) {
                loadingMessage.textContent = step.message;
            }
        }
    }, 500);
}

if (summaryForm && generateBtn) {
    summaryForm.addEventListener("submit", () => {
        if (generateBtn.disabled) return;
        generateBtn.disabled = true;
        if (generateBtnLabel) {
            generateBtnLabel.innerHTML = '<svg class="icon icon-sm"><use href="#i-sparkles"/></svg> Génération en cours...';
        }
        startLoading();
    });
}

const themeToggle = document.getElementById("themeToggle");

if (themeToggle) {
    try {
        if (localStorage.getItem("ssai-theme") === "dark") {
            document.body.classList.add("dark-theme");
        }
    } catch {}

    themeToggle.addEventListener("click", () => {
        const dark = document.body.classList.toggle("dark-theme");
        try { localStorage.setItem("ssai-theme", dark ? "dark" : "light"); } catch {}
    });
}

// Retour via le bouton « précédent » : la page peut être restaurée en cache.
window.addEventListener("pageshow", event => {
    if (event.persisted) stopLoading();
});

const summaryText = document.getElementById("summaryText");
const summaryFormatted = document.getElementById("summaryFormatted");
const karaokeStatus = document.getElementById("karaokeStatus");
const copyBtn = document.getElementById("copyBtn");
const copyBtnLabel = document.getElementById("copyBtnLabel");
const downloadBtn = document.getElementById("downloadBtn");
const readSummaryBtn = document.getElementById("readSummaryBtn");
const summaryAudio = document.getElementById("summaryAudio");
const audioLoading = document.getElementById("audioLoading");
const audioError = document.getElementById("audioError");
let currentAudioUrl = null;

// ---------- Rendu Markdown du résumé formaté ----------
function escapeHtml(text) {
    return text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}

function inlineFormat(text) {
    return escapeHtml(text)
        .replace(/`([^`]+)`/g, "<code>$1</code>")
        .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
        .replace(/\*([^*]+)\*/g, "<em>$1</em>");
}

function renderMarkdownToHtml(text) {
    if (!text || !text.trim()) return "";

    const lines = text.split(/\r?\n/);
    const parts = [];
    const hasTitle = lines.some(line => /^#\s+/.test(line.trim()));
    if (!hasTitle) {
        parts.push('<h1 class="summary-title">Résumé – SmartSummarizer AI</h1>');
    }

    let listType = null;
    let paragraph = [];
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

        if (!stripped) {
            closeParagraph();
            closeList();
            i += 1;
            continue;
        }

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

        const bullet = stripped.match(/^[-*•]\s+(.*)$/);
        if (bullet) {
            closeParagraph();
            openList("ul");
            parts.push(`<li>${inlineFormat(bullet[1].trim())}</li>`);
            i += 1;
            continue;
        }

        const numbered = stripped.match(/^\d+[.)]\s+(.*)$/);
        if (numbered) {
            closeParagraph();
            openList("ol");
            parts.push(`<li>${inlineFormat(numbered[1].trim())}</li>`);
            i += 1;
            continue;
        }

        closeList();
        paragraph.push(stripped);
        i += 1;
    }

    closeParagraph();
    closeList();
    return parts.join("\n");
}

// ---------- Karaoké : surlignage du mot prononcé pendant la lecture ----------
let karaokeWords = [];
let karaokeCumulative = [];
let karaokeTotalWeight = 0;
let karaokeLastIndex = -1;
let karaokeRafId = null;

function wrapWordsIn(container) {
    const walker = document.createTreeWalker(container, NodeFilter.SHOW_TEXT, {
        acceptNode(node) {
            if (!node.nodeValue.trim()) return NodeFilter.FILTER_REJECT;
            if (node.parentElement.closest(".code-header")) return NodeFilter.FILTER_REJECT;
            return NodeFilter.FILTER_ACCEPT;
        }
    });

    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);

    nodes.forEach(node => {
        const fragment = document.createDocumentFragment();
        node.nodeValue.split(/(\s+)/).forEach(part => {
            if (!part) return;
            if (/^\s+$/.test(part)) {
                fragment.appendChild(document.createTextNode(part));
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

function wordWeight(word) {
    const letters = word.replace(/[^\p{L}\p{N}]/gu, "").length;
    let weight = Math.max(1, letters);
    if (/[.!?…]$/.test(word)) weight += 4;
    else if (/[,;:]$/.test(word)) weight += 2;
    return weight;
}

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

function updateKaraoke() {
    if (!summaryAudio || !karaokeWords.length) return;
    const duration = summaryAudio.duration;
    if (!duration || !Number.isFinite(duration) || duration <= 0) return;

    const progress = Math.min(1, Math.max(0, summaryAudio.currentTime / duration));
    const index = Math.min(
        karaokeWords.length - 1,
        findWordIndex(progress * karaokeTotalWeight)
    );
    if (index === karaokeLastIndex) return;

    const start = karaokeLastIndex === -1 ? 0 : Math.min(karaokeLastIndex, index);
    const end = karaokeLastIndex === -1 ? karaokeWords.length - 1 : Math.max(karaokeLastIndex, index);
    for (let i = start; i <= end; i += 1) {
        karaokeWords[i].classList.toggle("active", i === index);
        karaokeWords[i].classList.toggle("spoken", i < index);
    }
    karaokeLastIndex = index;

    if (karaokeStatus) {
        karaokeStatus.hidden = false;
        karaokeStatus.textContent = `Karaoké : mot ${index + 1} / ${karaokeWords.length}`;
    }

    const active = karaokeWords[index];
    const rect = active.getBoundingClientRect();
    if (rect.top < 120 || rect.bottom > window.innerHeight - 120) {
        active.scrollIntoView({ block: "center", behavior: "smooth" });
    }
}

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

if (summaryAudio && summaryFormatted) {
    summaryAudio.addEventListener("playing", startKaraoke);
    summaryAudio.addEventListener("pause", () => {
        stopKaraokeLoop();
        karaokeWords.forEach(word => word.classList.remove("active"));
        karaokeLastIndex = -1;
    });
    summaryAudio.addEventListener("seeked", () => {
        karaokeLastIndex = -1;
        karaokeWords.forEach(word => word.classList.remove("active", "spoken"));
        updateKaraoke();
    });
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

if (copyBtn && summaryText && copyBtnLabel) {
    copyBtn.addEventListener("click", async () => {
        try {
            await navigator.clipboard.writeText(summaryText.value);
            copyBtnLabel.textContent = "Copié !";
            setTimeout(() => { copyBtnLabel.textContent = "Copier le résumé"; }, 1800);
        } catch {
            summaryText.select();
            document.execCommand("copy");
        }
    });
}

if (downloadBtn && summaryText) {
    downloadBtn.addEventListener("click", () => {
        const blob = new Blob([summaryText.value], { type: "text/plain;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = "resume_smart_summarizer.txt";
        link.click();
        URL.revokeObjectURL(url);
    });
}

if (readSummaryBtn && summaryText && summaryAudio) {
    readSummaryBtn.addEventListener("click", async () => {
        const summary = summaryText.value.trim();
        audioError.textContent = "";

        if (!summary) {
            audioError.textContent = "Aucun résumé à lire.";
            return;
        }

        try {
            readSummaryBtn.disabled = true;
            audioLoading.hidden = false;
            summaryAudio.hidden = true;

            const response = await fetch("/generate-audio", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ summary })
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
            if (currentAudioUrl) URL.revokeObjectURL(currentAudioUrl);
            currentAudioUrl = URL.createObjectURL(audioBlob);
            summaryAudio.src = currentAudioUrl;
            summaryAudio.hidden = false;
            await summaryAudio.play();
        } catch (error) {
            audioError.textContent = error.message;
        } finally {
            readSummaryBtn.disabled = false;
            audioLoading.hidden = true;
        }
    });
}
