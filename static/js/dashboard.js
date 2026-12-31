/* Dashboard interactions */
(function () {
  document.addEventListener("DOMContentLoaded", function () {
    const filterSel = document.getElementById("tfDashProjectFilter");
    if (filterSel) {
      filterSel.addEventListener("change", function () {
        if (filterSel.form) filterSel.form.submit();
      });
    }
  });
})();
