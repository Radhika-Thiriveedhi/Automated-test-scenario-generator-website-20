/* Analysis table filtering for functions, parameters, and conditions */
(function () {
  document.addEventListener("DOMContentLoaded", function () {
    const filterInput = document.getElementById("tfAnalysisSearch");
    if (!filterInput) return;
    filterInput.addEventListener("input", function () {
      const q = filterInput.value.trim().toLowerCase();
      document.querySelectorAll("[data-filter-row]").forEach(function (row) {
        row.style.display = row.innerText.toLowerCase().includes(q) ? "" : "none";
      });
    });
  });
})();
