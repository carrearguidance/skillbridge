const sidebar = document.querySelector("#sidebar");
const sidebarToggle = document.querySelector(".sidebar-toggle");

sidebarToggle.addEventListener("click", () => {
  const open = sidebar.classList.toggle("open");
  sidebarToggle.setAttribute("aria-expanded", String(open));
});

const storedName = localStorage.getItem("skillbridgeStudentName");
if (storedName) {
  const initials = storedName.split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase();
  document.querySelector("#header-name").textContent = storedName;
  document.querySelector("#header-avatar").textContent = initials;
}

const fileInput = document.querySelector("#resume-file");
const dropzone = document.querySelector("#upload-dropzone");
const previewEmpty = document.querySelector("#preview-empty");
const pdfFrame = document.querySelector("#pdf-frame");
const analyzeButton = document.querySelector("#analyze-button");
const uploadTitle = document.querySelector("#upload-title");
const uploadSubtitle = document.querySelector("#upload-subtitle");
const resultsColumn = document.querySelector("#results-column");

let previewUrl = null;

const showFile = (file) => {
  if (!file) return;
  if (file.type !== "application/pdf" && !file.name.toLowerCase().endsWith(".pdf")) {
    uploadTitle.textContent = "Please upload a PDF resume";
    uploadSubtitle.textContent = "Only PDF format is supported";
    return;
  }
  if (file.size > 10 * 1024 * 1024) {
    uploadTitle.textContent = "Resume is too large";
    uploadSubtitle.textContent = "Maximum file size is 10 MB";
    return;
  }

  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = URL.createObjectURL(file);
  pdfFrame.src = previewUrl;
  pdfFrame.style.display = "block";
  previewEmpty.style.display = "none";
  uploadTitle.textContent = file.name;
  uploadSubtitle.textContent = `${(file.size / 1024 / 1024).toFixed(2)} MB · Ready to analyze`;
  analyzeButton.disabled = false;
};

fileInput.addEventListener("change", () => showFile(fileInput.files[0]));

["dragenter", "dragover"].forEach((eventName) => {
  dropzone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropzone.classList.add("dragging");
  });
});

["dragleave", "drop"].forEach((eventName) => {
  dropzone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropzone.classList.remove("dragging");
  });
});

dropzone.addEventListener("drop", (event) => {
  showFile(event.dataTransfer.files[0]);
});

analyzeButton.addEventListener("click", () => {
  analyzeButton.classList.add("loading");
  analyzeButton.querySelector("span").textContent = "Analyzing...";
  analyzeButton.disabled = true;
  resultsColumn.classList.add("analyzing");

  window.setTimeout(() => {
    analyzeButton.classList.remove("loading");
    analyzeButton.querySelector("span").textContent = "Analyze Resume";
    analyzeButton.disabled = false;
    resultsColumn.classList.remove("analyzing");

    document.querySelector("#score-ring").style.setProperty("--score", "78");
    document.querySelector("#match-score").textContent = "78%";
    document.querySelector("#match-label").textContent = "Strong match";
    document.querySelector("#match-description").textContent = "Your resume aligns well with Front-end Developer roles.";
    document.querySelector("#summary-text").textContent = "You match 78% of the skills for Front-end Developer roles.";
  }, 900);
});
