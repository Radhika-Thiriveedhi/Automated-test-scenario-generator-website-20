/* Project portfolio filtering and delete confirmations */
(function () {
  document.addEventListener("DOMContentLoaded", function () {
    const searchInput = document.getElementById("tfProjectSearch");
    if (searchInput) {
      searchInput.addEventListener("input", function () {
        const q = searchInput.value.trim().toLowerCase();
        document.querySelectorAll("[data-project-card]").forEach(function (card) {
          const text = card.innerText.toLowerCase();
          card.style.display = text.includes(q) ? "" : "none";
        });
      });
    }
  });
})();
