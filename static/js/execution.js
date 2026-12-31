/* Execution terminal filtering and feedback */
(function () {
  document.addEventListener("DOMContentLoaded", function () {
    const filterSel = document.getElementById("tfExecOutcomeFilter");
    if (filterSel) {
      filterSel.addEventListener("change", function () {
        const val = filterSel.value;
        document.querySelectorAll("[data-exec-outcome]").forEach(function (row) {
          row.style.display = !val || row.getAttribute("data-exec-outcome") === val ? "" : "none";
        });
      });
    }
  });
})();
