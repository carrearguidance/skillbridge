const sidebar = document.querySelector("#sidebar");
const sidebarToggle = document.querySelector(".sidebar-toggle");
const catalog = document.querySelector("#assessment-catalog");
const statusMessage = document.querySelector("#assessment-status");
const takingPanel = document.querySelector("#assessment-taking");
const resultsPanel = document.querySelector("#assessment-results");
const assessmentForm = document.querySelector("#assessment-form");
let currentAssessment = null;

sidebarToggle.addEventListener("click", () => {
  const open = sidebar.classList.toggle("open");
  sidebarToggle.setAttribute("aria-expanded", String(open));
});

const setStatus = (message, isError = false) => {
  statusMessage.textContent = message;
  statusMessage.classList.toggle("error", isError);
};

const requestJson = async (url, options) => {
  const response = await fetch(url, {
    ...options,
    headers: {
      Accept: "application/json",
      ...(options && options.headers)
    }
  });
  const result = await response.json();
  if (response.status === 401) {
    window.location.href = "/login.html";
    throw new Error("Please sign in again.");
  }
  if (!response.ok) throw new Error(result.error || "The request could not be completed.");
  return result;
};

const makeCatalogCard = (assessment) => {
  const card = document.createElement("article");
  card.className = "assessment-card";
  const field = document.createElement("p");
  field.className = "assessment-card-field";
  field.textContent = assessment.field_of_study;
  const title = document.createElement("h2");
  title.textContent = assessment.title;
  const description = document.createElement("p");
  description.textContent = assessment.description;
  const count = document.createElement("small");
  count.textContent = `${assessment.question_count} questions`;
  const actions = document.createElement("div");
  actions.className = "assessment-card-actions";
  const start = document.createElement("button");
  start.type = "button";
  start.className = "button primary";
  start.textContent = "Start assessment";
  start.addEventListener("click", () => loadAssessment(assessment.id));
  const result = document.createElement("button");
  result.type = "button";
  result.className = "button secondary";
  result.textContent = "Latest result";
  result.addEventListener("click", () => loadLatestResult(assessment.id));
  actions.append(start, result);
  card.append(field, title, description, count, actions);
  return card;
};

const loadCatalog = async () => {
  try {
    const data = await requestJson("/api/assessments");
    catalog.replaceChildren();
    if (!data.assessments.length) {
      const empty = document.createElement("p");
      empty.className = "dashboard-empty-state";
      empty.textContent = "No assessments are available yet.";
      catalog.append(empty);
      return;
    }
    data.assessments.forEach((assessment) => catalog.append(makeCatalogCard(assessment)));
  } catch (error) {
    setStatus(error.message || "Assessments could not be loaded.", true);
  }
};

const renderQuestions = (questions) => {
  const questionList = document.querySelector("#assessment-questions");
  questionList.replaceChildren();
  questions.forEach((question, index) => {
    const fieldset = document.createElement("fieldset");
    fieldset.className = "assessment-question";
    const legend = document.createElement("legend");
    legend.textContent = `${index + 1}. ${question.prompt}`;
    const skill = document.createElement("p");
    skill.className = "assessment-question-skill";
    skill.textContent = question.skill;
    fieldset.append(legend, skill);

    question.options.forEach((option) => {
      const label = document.createElement("label");
      label.className = "assessment-option";
      const input = document.createElement("input");
      input.type = "radio";
      input.name = `question-${question.id}`;
      input.value = option.key;
      input.required = true;
      const answer = document.createElement("span");
      answer.textContent = option.text;
      label.append(input, answer);
      fieldset.append(label);
    });
    questionList.append(fieldset);
  });
};

const loadAssessment = async (assessmentId) => {
  try {
    const data = await requestJson(`/api/assessments/${assessmentId}/questions`);
    currentAssessment = data;
    document.querySelector("#assessment-title").textContent = data.assessment.title;
    document.querySelector("#assessment-field").textContent = data.assessment.field_of_study;
    document.querySelector("#assessment-description").textContent = data.assessment.description;
    renderQuestions(data.questions);
    catalog.hidden = true;
    resultsPanel.hidden = true;
    takingPanel.hidden = false;
    setStatus("");
    takingPanel.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) {
    setStatus(error.message || "Assessment could not be opened.", true);
  }
};

const renderSkillGroup = (selector, skills, emptyMessage) => {
  const container = document.querySelector(selector);
  container.replaceChildren();
  if (!skills.length) {
    const empty = document.createElement("p");
    empty.className = "assessment-no-skills";
    empty.textContent = emptyMessage;
    container.append(empty);
    return;
  }
  skills.forEach((item) => {
    const result = document.createElement("p");
    result.className = "assessment-skill-result";
    result.textContent = `${item.skill}: ${item.percentage}% (${item.correct}/${item.total})`;
    container.append(result);
  });
};

const renderResults = (result) => {
  document.querySelector("#assessment-score").textContent =
    `Score: ${result.score} / ${result.max_score} (${result.percentage}%)`;
  renderSkillGroup(
    "#strong-skills",
    result.skill_results.filter((item) => item.status === "strong"),
    "Keep building your strengths."
  );
  renderSkillGroup(
    "#developing-skills",
    result.skill_results.filter((item) => item.status === "developing"),
    "No developing skills to show."
  );
  renderSkillGroup(
    "#weak-skills",
    result.skill_results.filter((item) => item.status === "weak"),
    "No skills need extra practice right now."
  );
  takingPanel.hidden = true;
  catalog.hidden = true;
  resultsPanel.hidden = false;
  resultsPanel.scrollIntoView({ behavior: "smooth", block: "start" });
};

const loadLatestResult = async (assessmentId) => {
  try {
    currentAssessment = { assessment: { id: assessmentId } };
    const result = await requestJson(`/api/assessments/${assessmentId}/results`);
    renderResults(result);
    setStatus("");
  } catch (error) {
    setStatus(error.message || "No assessment result is available yet.", true);
  }
};

assessmentForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!currentAssessment) return;

  const answers = currentAssessment.questions.map((question) => {
    const selected = assessmentForm.elements[`question-${question.id}`].value;
    return { questionId: question.id, selectedOption: selected };
  });
  if (answers.some((answer) => !answer.selectedOption)) {
    setStatus("Answer every question before submitting.", true);
    return;
  }

  const submitButton = assessmentForm.querySelector('button[type="submit"]');
  submitButton.disabled = true;
  setStatus("");
  try {
    const result = await requestJson(
      "/api/assessments/submit",
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          assessmentId: currentAssessment.assessment.id,
          answers
        })
      }
    );
    renderResults(result);
  } catch (error) {
    setStatus(error.message || "Assessment could not be submitted.", true);
  } finally {
    submitButton.disabled = false;
  }
});

document.querySelector("#assessment-cancel").addEventListener("click", () => {
  takingPanel.hidden = true;
  catalog.hidden = false;
  setStatus("");
});

document.querySelector("#assessment-retake").addEventListener("click", () => {
  if (currentAssessment) loadAssessment(currentAssessment.assessment.id);
});

document.querySelector("#assessment-back").addEventListener("click", () => {
  resultsPanel.hidden = true;
  catalog.hidden = false;
  setStatus("");
});

loadCatalog();
