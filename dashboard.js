const sidebar = document.querySelector("#sidebar");
const sidebarToggle = document.querySelector(".sidebar-toggle");
const statusMessage = document.querySelector("#dashboard-status");

sidebarToggle.addEventListener("click", () => {
  const open = sidebar.classList.toggle("open");
  sidebarToggle.setAttribute("aria-expanded", String(open));
});

document.querySelector("#dashboard-date").textContent = new Intl.DateTimeFormat("en-US", {
  weekday: "long",
  year: "numeric",
  month: "long",
  day: "numeric"
}).format(new Date());

const setText = (selector, value) => {
  document.querySelector(selector).textContent =
    value === null || value === undefined || value === "" ? "—" : String(value);
};

const formatNumber = (value) => Number(value).toLocaleString(undefined, {
  maximumFractionDigits: 1
});

const formatDate = (value) => {
  if (!value) return "";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? value
    : new Intl.DateTimeFormat("en-US", { dateStyle: "medium" }).format(date);
};

const showEmptyState = (list, message) => {
  const empty = document.createElement("p");
  empty.className = "dashboard-empty-state";
  empty.textContent = message;
  list.replaceChildren(empty);
};

const createCourseRecord = (course, type) => {
  const record = document.createElement("article");
  record.className = "dashboard-course-record";

  const heading = document.createElement("div");
  heading.className = "dashboard-record-heading";
  const title = document.createElement("strong");
  title.textContent = course.title;
  heading.append(title);
  record.append(heading);

  if (course.description) {
    const description = document.createElement("p");
    description.className = "dashboard-record-description";
    description.textContent = course.description;
    record.append(description);
  }

  if (type === "enrolled") {
    const progress = Math.max(0, Math.min(100, Number(course.progress_percent) || 0));
    const progressText = document.createElement("small");
    progressText.textContent = `${formatNumber(progress)}% complete`;
    record.append(progressText);

    const track = document.createElement("div");
    track.className = "dashboard-progress-track";
    track.setAttribute("role", "progressbar");
    track.setAttribute("aria-label", `${course.title} progress`);
    track.setAttribute("aria-valuemin", "0");
    track.setAttribute("aria-valuemax", "100");
    track.setAttribute("aria-valuenow", String(progress));
    const fill = document.createElement("span");
    fill.style.width = `${progress}%`;
    track.append(fill);
    record.append(track);
  } else {
    const detail = document.createElement("small");
    if (type === "completed") {
      const completedDate = formatDate(course.completed_at);
      detail.textContent = completedDate ? `Completed ${completedDate}` : "Completed";
    } else if (type === "recommended") {
      detail.textContent = course.skills_to_improve.length
        ? `Skills to improve: ${course.skills_to_improve.join(", ")} · ${course.match_score}% match`
        : `${course.field_of_study} · ${course.match_score}% match`;
    } else {
      detail.textContent = course.field_of_study;
    }
    record.append(detail);
  }

  return record;
};

const renderCourseList = (selector, courses, type, emptyMessage) => {
  const list = document.querySelector(selector);
  list.replaceChildren();
  if (!courses.length) {
    showEmptyState(list, emptyMessage);
    return;
  }
  courses.forEach((course) => list.append(createCourseRecord(course, type)));
};

const renderAssessmentScores = (scores) => {
  const list = document.querySelector("#assessment-score-list");
  list.replaceChildren();
  if (!scores.length) {
    showEmptyState(list, "Assessment scores will appear here when available.");
    return;
  }

  scores.forEach((assessment) => {
    const row = document.createElement("article");
    row.className = "dashboard-score-record";
    const name = document.createElement("strong");
    name.textContent = assessment.assessment_name;
    const result = document.createElement("span");
    result.textContent = `${formatNumber(assessment.score)} / ${formatNumber(assessment.max_score)}`;
    row.append(name, result);

    const date = formatDate(assessment.assessed_at);
    if (date) {
      const detail = document.createElement("small");
      detail.textContent = date;
      row.append(detail);
    }
    list.append(row);
  });
};

const renderSkillProfile = (skills) => {
  const list = document.querySelector("#skill-profile-list");
  list.replaceChildren();
  if (!skills.length) {
    showEmptyState(list, "Complete an assessment to identify strong skills and skills to improve.");
    return;
  }
  skills.forEach((skill) => {
    const item = document.createElement("div");
    item.className = `dashboard-skill-item ${skill.status}`;
    const label = document.createElement("strong");
    label.textContent = skill.skill;
    const result = document.createElement("span");
    const status = skill.status === "strong"
      ? "Strong"
      : skill.status === "weak"
        ? "Needs practice"
        : "Developing";
    result.textContent = `${status} · ${formatNumber(skill.percentage)}%`;
    item.append(label, result);
    list.append(item);
  });
};

const renderDashboard = (data) => {
  const { student, summary } = data;
  const initials = student.name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0] || "")
    .join("")
    .toUpperCase();

  document.querySelector("#admin-dashboard-link").hidden = student.role !== "admin";
  setText("#header-name", student.name);
  setText("#header-role", student.role === "admin" ? "Admin" : "Student");
  setText("#header-avatar", initials);
  setText("#welcome-name", student.name.split(/\s+/)[0]);
  setText("#student-name", student.name);
  setText("#student-email", student.email);
  setText("#student-phone", student.phone);
  setText("#student-education", student.education_level);
  setText("#student-field", student.field_of_study);

  setText("#enrolled-count", summary.enrolled_course_count);
  setText("#completed-count", summary.completed_course_count);
  setText("#overall-progress", `${formatNumber(summary.overall_progress)}%`);
  setText(
    "#assessment-average",
    summary.assessment_average === null ? "—" : `${formatNumber(summary.assessment_average)}%`
  );

  renderCourseList(
    "#enrolled-course-list",
    data.enrolled_courses,
    "enrolled",
    "You are not enrolled in any courses yet."
  );
  renderCourseList(
    "#completed-course-list",
    data.completed_courses,
    "completed",
    "Completed courses will appear here."
  );
  renderCourseList(
    "#recommended-course-list",
    data.recommended_courses,
    "recommended",
    "There are no course recommendations for your field right now."
  );
  renderSkillProfile(data.skill_profile);
  renderAssessmentScores(data.assessment_scores);
};

const loadDashboard = async () => {
  try {
    const response = await fetch("/api/dashboard", {
      headers: { Accept: "application/json" }
    });
    const result = await response.json();
    if (response.status === 401) {
      window.location.href = "/login.html";
      return;
    }
    if (!response.ok) {
      throw new Error(result.error || "Dashboard data could not be loaded.");
    }
    renderDashboard(result);
  } catch (error) {
    statusMessage.textContent = error.message || "Dashboard data could not be loaded.";
  }
};

loadDashboard();
