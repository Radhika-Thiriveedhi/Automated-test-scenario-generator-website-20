/* Coverage filter helpers */
(function () {
  document.addEventListener("DOMContentLoaded", function () {
    const onlyUntested = document.getElementById("tfOnlyUntested");
    if (onlyUntested) {
      onlyUntested.addEventListener("change", function () {
        document.querySelectorAll("[data-cov-covered]").forEach(function (row) {
          const isCov = row.getAttribute("data-cov-covered") === "1";
          row.style.display = onlyUntested.checked && isCov ? "none" : "";
        });
      });
    }
  });
})();
