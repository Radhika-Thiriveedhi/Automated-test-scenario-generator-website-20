/* Global workbench interactions, drawer toggle, CSRF headers, and clipboard copy */
(function () {
  const sidebar = document.getElementById("tfSidebar");
  const backdrop = document.getElementById("tfDrawerBackdrop");
  const toggleBtn = document.getElementById("tfMobileMenuBtn");

  function closeDrawer() {
    if (sidebar) sidebar.classList.remove("open");
    if (backdrop) backdrop.classList.remove("open");
  }

  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener("click", function () {
      sidebar.classList.toggle("open");
      if (backdrop) backdrop.classList.toggle("open");
    });
  }
  if (backdrop) {
    backdrop.addEventListener("click", closeDrawer);
  }

  // Copy code snippet helper
  document.addEventListener("click", function (ev) {
    const btn = ev.target.closest("[data-copy-target]");
    if (!btn) return;
    const targetId = btn.getAttribute("data-copy-target");
    const targetEl = document.getElementById(targetId);
    if (!targetEl) return;
    const text = targetEl.innerText || targetEl.value || "";
    navigator.clipboard.writeText(text).then(function () {
      const original = btn.innerText;
      btn.innerText = "Copied";
      setTimeout(function () {
        btn.innerText = original;
      }, 1400);
    });
  });

  // Auto-submit project filter selects when marked with data-auto-submit
  document.querySelectorAll("select[data-auto-submit]").forEach(function (sel) {
    sel.addEventListener("change", function () {
      if (sel.form) sel.form.submit();
    });
  });
})();

window.TestForge = window.TestForge || {};
window.TestForge.getCsrfToken = function () {
  const meta = document.querySelector('meta[name="csrf-token"]');
  return meta ? meta.getAttribute("content") : "";
};
