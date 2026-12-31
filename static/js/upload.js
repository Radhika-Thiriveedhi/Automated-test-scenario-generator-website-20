/* Drag-and-drop file upload and snippet/file mode switching */
(function () {
  document.addEventListener("DOMContentLoaded", function () {
    const dropzone = document.getElementById("tfDropzone");
    const fileInput = document.getElementById("tfFileInput");
    const fileLabel = document.getElementById("tfFileSelectedName");
    const modeRadios = document.querySelectorAll('input[name="upload_mode"]');
    const filePanel = document.getElementById("tfFileUploadPanel");
    const snippetPanel = document.getElementById("tfSnippetUploadPanel");

    function updateMode() {
      const checked = document.querySelector('input[name="upload_mode"]:checked');
      if (!checked || !filePanel || !snippetPanel) return;
      if (checked.value === "snippet") {
        filePanel.classList.add("d-none");
        snippetPanel.classList.remove("d-none");
      } else {
        filePanel.classList.remove("d-none");
        snippetPanel.classList.add("d-none");
      }
    }

    modeRadios.forEach(function (r) {
      r.addEventListener("change", updateMode);
    });
    updateMode();

    if (dropzone && fileInput) {
      dropzone.addEventListener("click", function () {
        fileInput.click();
      });
      dropzone.addEventListener("dragover", function (e) {
        e.preventDefault();
        dropzone.classList.add("drag-over");
      });
      dropzone.addEventListener("dragleave", function () {
        dropzone.classList.remove("drag-over");
      });
      dropzone.addEventListener("drop", function (e) {
        e.preventDefault();
        dropzone.classList.remove("drag-over");
        if (e.dataTransfer.files && e.dataTransfer.files.length) {
          fileInput.files = e.dataTransfer.files;
          if (fileLabel) fileLabel.textContent = e.dataTransfer.files[0].name;
        }
      });
      fileInput.addEventListener("change", function () {
        if (fileInput.files && fileInput.files.length && fileLabel) {
          fileLabel.textContent = fileInput.files[0].name;
        }
      });
    }
  });
})();
