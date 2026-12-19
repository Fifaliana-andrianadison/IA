// ============================================================================
// static/js/common.js
// ----------------------------------------------------------------------------
// Comportements partagés par toutes les pages (résumé et extraction CIN) :
//   - bascule du thème clair / sombre, mémorisée dans localStorage.
// ============================================================================

(function () {
    const toggle = document.getElementById("themeToggle");
    if (!toggle) return;

    // Restaure le choix précédent au chargement de chaque page.
    try {
        if (localStorage.getItem("ssai-theme") === "dark") {
            document.body.classList.add("dark-theme");
        }
    } catch (_) {}

    toggle.addEventListener("click", () => {
        const dark = document.body.classList.toggle("dark-theme");
        try {
            localStorage.setItem("ssai-theme", dark ? "dark" : "light");
        } catch (_) {}
    });
})();
