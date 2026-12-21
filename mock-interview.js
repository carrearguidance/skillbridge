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

const questions = {
  frontend: [
    "Tell us about yourself and your interest in front-end development.",
    "How would you make a web page accessible to a wider range of users?",
    "Describe a difficult coding problem you solved.",
    "How do you decide when to use React state or external state management?",
    "How would you improve the performance of a slow web application?"
  ],
  designer: [
    "Describe your design process from research to final interface.",
    "How do you prioritize conflicting feedback from stakeholders?",
    "Tell us about a project that improved usability.",
    "How do you validate a design before implementation?",
    "How do you communicate design decisions to developers?"
  ],
  analyst: [
    "How do you approach a new data analysis request?",
    "Describe a time when data changed a business decision.",
    "How do you handle missing or unreliable data?",
    "Explain a technical finding to a non-technical audience.",
    "Which metrics would you use to evaluate a product launch?"
  ]
};

let selectedDifficulty = "beginner";
let currentQuestion = 0;
let selectedRole = "frontend";

const roleSelect = document.querySelector("#job-role");
const questionText = document.querySelector("#question-text");
const questionStatus = document.querySelector("#question-status");
const difficultyLabel = document.querySelector("#difficulty-label");
const answerInput = document.querySelector("#answer-input");
const wordCount = document.querySelector("#word-count");
const dots = [...document.querySelectorAll("#question-dots span")];
const feedbackPanel = document.querySelector("#feedback-panel");

const updateQuestion = () => {
  questionText.textContent = questions[selectedRole][currentQuestion];
  questionStatus.textContent = `Question ${currentQuestion + 1} of 5`;
  difficultyLabel.textContent = selectedDifficulty[0].toUpperCase() + selectedDifficulty.slice(1);
  answerInput.value = "";
  wordCount.textContent = "0 words";
  dots.forEach((dot, index) => {
    dot.className = index < currentQuestion ? "complete" : index === currentQuestion ? "active" : "";
  });
  feedbackPanel.classList.add("pending");
};

document.querySelectorAll(".difficulty-option").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".difficulty-option").forEach((item) => item.classList.remove("active"));
    button.classList.add("active");
    selectedDifficulty = button.dataset.difficulty;
    difficultyLabel.textContent = selectedDifficulty[0].toUpperCase() + selectedDifficulty.slice(1);
  });
});

roleSelect.addEventListener("change", () => {
  selectedRole = roleSelect.value;
  currentQuestion = 0;
  updateQuestion();
});

answerInput.addEventListener("input", () => {
  const count = answerInput.value.trim() ? answerInput.value.trim().split(/\s+/).length : 0;
  wordCount.textContent = `${count} ${count === 1 ? "word" : "words"}`;
});

document.querySelector("#submit-answer").addEventListener("click", () => {
  if (!answerInput.value.trim()) {
    answerInput.focus();
    document.querySelector("#answer-tip").textContent = "Please enter an answer before submitting.";
    return;
  }

  feedbackPanel.classList.remove("pending");
  const score = 76 + ((currentQuestion * 3 + answerInput.value.length) % 17);
  document.querySelector("#feedback-score").innerHTML = `<strong>${score}</strong><small>/100</small>`;
  document.querySelector("#feedback-strengths").innerHTML =
    "<li>Clear and relevant structure</li><li>Good understanding of the topic</li>";
  document.querySelector("#feedback-improvements").innerHTML =
    "<li>Add a measurable project outcome</li><li>Explain your reasoning with a concrete example</li>";

  if (currentQuestion < 4) {
    currentQuestion += 1;
    window.setTimeout(updateQuestion, 650);
  } else {
    dots.forEach((dot) => dot.className = "complete");
    questionStatus.textContent = "Interview complete";
  }
});

document.querySelector("#start-session").addEventListener("click", () => {
  currentQuestion = 0;
  updateQuestion();
  feedbackPanel.classList.remove("pending");
});

document.querySelector("#new-interview").addEventListener("click", () => {
  currentQuestion = 0;
  answerInput.value = "";
  updateQuestion();
});
