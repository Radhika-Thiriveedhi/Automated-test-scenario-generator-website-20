/* Interactive test case table filtering and inline CSRF-safe status toggling */
(function () {
  document.addEventListener("DOMContentLoaded", function () {
    const searchInput = document.getElementById("tfTestCaseSearch");
    if (searchInput) {
      searchInput.addEventListener("input", function () {
        const q = searchInput.value.trim().toLowerCase();
        document.querySelectorAll("[data-tc-row]").forEach(function (row) {
          row.style.display = row.innerText.toLowerCase().includes(q) ? "" : "none";
        });
      });
    }

    document.addEventListener("click", function (ev) {
      const btn = ev.target.closest("[data-tc-status-btn]");
      if (!btn) return;
      ev.preventDefault();
      const tcId = btn.getAttribute("data-tc-id");
      const status = btn.getAttribute("data-tc-status-btn");
      fetch("/test-cases/" + tcId + "/status", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Requested-With": "XMLHttpRequest",
          "X-CSRF-Token": window.TestForge.getCsrfToken(),
        },
        body: JSON.stringify({ status: status }),
      })
        .then(function (r) {
          return r.json();
        })
        .then(function (data) {
          if (data.ok) {
            const badge = document.getElementById("tf-status-badge-" + tcId);
            if (badge) {
              badge.textContent = status.toUpperCase();
              badge.className =
                "tf-badge " +
                (status === "approved"
                  ? "tf-badge-sage"
                  : status === "rejected"
                  ? "tf-badge-crimson"
                  : "tf-badge-amber");
            }
          }
        })
        .catch(function () {});
    });
  });
})();
