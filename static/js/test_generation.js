/* Live Pytest snippet preview inside Custom Test Input Builder */
(function () {
  document.addEventListener("DOMContentLoaded", function () {
    const fnSel = document.getElementById("tfCustomFn");
    const argsEl = document.getElementById("tfCustomArgs");
    const kwargsEl = document.getElementById("tfCustomKwargs");
    const expEl = document.getElementById("tfCustomExpected");
    const excEl = document.getElementById("tfCustomException");
    const previewEl = document.getElementById("tfCustomPytestPreview");

    if (!previewEl || !fnSel) return;

    function updatePreview() {
      const opt = fnSel.options[fnSel.selectedIndex];
      const fnName = (opt && opt.getAttribute("data-fn-name")) || "target_function";
      const argsRaw = (argsEl && argsEl.value.trim()) || "[]";
      const kwargsRaw = (kwargsEl && kwargsEl.value.trim()) || "{}";
      const expRaw = (expEl && expEl.value.trim()) || "";
      const excRaw = (excEl && excEl.value.trim()) || "";

      const callPreview = fnName + "(" + argsRaw.replace(/^\[|\]$/g, "") + (kwargsRaw !== "{}" ? ", **" + kwargsRaw : "") + ")";
      if (excRaw) {
        previewEl.textContent =
          "def test_" + fnName + "_custom():\n    with pytest.raises(" + excRaw + "):\n        " + callPreview;
      } else if (expRaw) {
        previewEl.textContent =
          "def test_" + fnName + "_custom():\n    assert " + callPreview + " == " + expRaw;
      } else {
        previewEl.textContent =
          "def test_" + fnName + "_custom():\n    result = " + callPreview + "\n    assert result is not None";
      }
    }

    [fnSel, argsEl, kwargsEl, expEl, excEl].forEach(function (el) {
      if (el) el.addEventListener("input", updatePreview);
      if (el) el.addEventListener("change", updatePreview);
    });
    updatePreview();
  });
})();
