const sidebar = document.querySelector("#sidebar");
const sidebarToggle = document.querySelector(".sidebar-toggle");
const statusMessage = document.querySelector("#course-page-status");
const courseList = document.querySelector("#course-list");
const adminManagement = document.querySelector("#admin-management");
const courseForm = document.querySelector("#course-form");
const enrollmentForm = document.querySelector("#enrollment-form");
const lessonForm = document.querySelector("#lesson-form");
const courseSelect = enrollmentForm.elements.courseId;
const detailsDialog = document.querySelector("#course-details-dialog");
let courses = [];
let canManageCourses = false;
let editingCourseId = null;
let currentCourseId = null;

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

const makeButton = (label, action, courseId, className = "button secondary") => {
  const button = document.createElement("button");
  button.type = "button";
  button.className = className;
  button.textContent = label;
  button.dataset.action = action;
  button.dataset.courseId = courseId;
  return button;
};

const makeCourseCard = (course) => {
  const card = document.createElement("article");
  card.className = "course-catalog-card";

  const field = document.createElement("p");
  field.className = "course-catalog-field";
  field.textContent = course.field_of_study;
  const title = document.createElement("h2");
  title.textContent = course.title;
  const description = document.createElement("p");
  description.className = "course-catalog-description";
  description.textContent = course.description;
  const skills = document.createElement("p");
  skills.className = "course-catalog-skills";
  skills.textContent = `Skills: ${course.skills.join(", ")}`;

  const actions = document.createElement("div");
  actions.className = "course-card-actions";
  actions.append(makeButton("View details", "details", course.id));
  if (canManageCourses) {
    actions.append(
      makeButton("Edit", "edit", course.id),
      makeButton("Delete", "delete", course.id, "button danger")
    );
  }

  card.append(field, title, description, skills, actions);
  return card;
};

const populateCourseSelect = () => {
  courseSelect.replaceChildren(new Option("Select a course", ""));
  courses.forEach((course) => {
    courseSelect.add(new Option(course.title, String(course.id)));
  });
};

const renderCourses = (data) => {
  courses = data.courses;
  canManageCourses = data.can_manage;
  adminManagement.hidden = !canManageCourses;

  const student = data.user;
  document.querySelector("#header-name").textContent = student.name;
  document.querySelector("#header-role").textContent = student.role === "admin" ? "Admin" : "Student";
  document.querySelector("#header-avatar").textContent = student.name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0] || "")
    .join("")
    .toUpperCase();

  courseList.replaceChildren();
  if (!courses.length) {
    const empty = document.createElement("p");
    empty.className = "dashboard-empty-state";
    empty.textContent = "No courses are available yet.";
    courseList.append(empty);
  } else {
    courses.forEach((course) => courseList.append(makeCourseCard(course)));
  }
  populateCourseSelect();
};

const loadCourses = async () => {
  try {
    const data = await requestJson("/api/courses");
    renderCourses(data);
  } catch (error) {
    setStatus(error.message || "Courses could not be loaded.", true);
  }
};

const resetCourseForm = () => {
  editingCourseId = null;
  courseForm.reset();
  document.querySelector("#course-form-heading").textContent = "Add a course";
  document.querySelector("#course-submit").textContent = "Add course";
  document.querySelector("#course-cancel").hidden = true;
};

const showCourseDetails = async (courseId) => {
  try {
    const [{ course }, lessonsData] = await Promise.all([
      requestJson(`/api/courses/${courseId}`),
      requestJson(`/api/courses/${courseId}/lessons`)
    ]);
    currentCourseId = courseId;
    document.querySelector("#course-details-title").textContent = course.title;
    document.querySelector("#course-details-field").textContent = course.field_of_study;
    document.querySelector("#course-details-skills").textContent =
      course.skills.length ? `Skills: ${course.skills.join(", ")}` : "";
    document.querySelector("#course-details-description").textContent = course.description;
    document.querySelector("#course-progress").textContent = lessonsData.is_enrolled
      ? `${Number(lessonsData.progress_percent).toLocaleString(undefined, { maximumFractionDigits: 1 })}% complete`
      : "";
    document.querySelector("#course-lesson-status").textContent =
      !lessonsData.can_manage && !lessonsData.is_enrolled
        ? "Enroll in this course to track lesson completion."
        : "";
    lessonForm.hidden = !lessonsData.can_manage;
    renderCourseLessons(lessonsData);
    if (!detailsDialog.open) detailsDialog.showModal();
  } catch (error) {
    setStatus(error.message || "Course details could not be loaded.", true);
  }
};

const renderCourseLessons = (data) => {
  const list = document.querySelector("#course-lesson-list");
  list.replaceChildren();
  if (!data.lessons.length) {
    const empty = document.createElement("p");
    empty.className = "dashboard-empty-state";
    empty.textContent = "No lessons are available for this course yet.";
    list.append(empty);
    return;
  }

  data.lessons.forEach((lesson) => {
    const row = document.createElement("div");
    row.className = "course-lesson-row";
    const title = document.createElement("span");
    title.textContent = `${lesson.order}. ${lesson.title}`;
    row.append(title);
    if (data.is_enrolled) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = lesson.completed ? "lesson-complete completed" : "lesson-complete";
      button.textContent = lesson.completed ? "Completed ✓" : "Mark complete";
      button.disabled = lesson.completed;
      button.dataset.lessonId = lesson.id;
      row.append(button);
    }
    list.append(row);
  });
};

courseList.addEventListener("click", async (event) => {
  const button = event.target.closest("button[data-action]");
  if (!button) return;

  const courseId = Number(button.dataset.courseId);
  const course = courses.find((item) => item.id === courseId);
  if (button.dataset.action === "details") {
    await showCourseDetails(courseId);
  } else if (button.dataset.action === "edit" && canManageCourses && course) {
    editingCourseId = courseId;
    courseForm.elements.title.value = course.title;
    courseForm.elements.description.value = course.description;
    courseForm.elements.fieldOfStudy.value = course.field_of_study;
    courseForm.elements.skills.value = course.skills.join(", ");
    document.querySelector("#course-form-heading").textContent = "Edit course";
    document.querySelector("#course-submit").textContent = "Save changes";
    document.querySelector("#course-cancel").hidden = false;
    courseForm.scrollIntoView({ behavior: "smooth", block: "center" });
  } else if (button.dataset.action === "delete" && canManageCourses) {
    if (!window.confirm("Delete this course? Courses with enrollments cannot be deleted.")) return;
    try {
      const result = await requestJson(`/api/courses/${courseId}`, { method: "DELETE" });
      setStatus(result.message);
      await loadCourses();
    } catch (error) {
      setStatus(error.message || "Course could not be deleted.", true);
    }
  }
});

document.querySelector("#course-lesson-list").addEventListener("click", async (event) => {
  const button = event.target.closest("button[data-lesson-id]");
  if (!button) return;

  try {
    const result = await requestJson(
      `/api/progress/${button.dataset.lessonId}`,
      {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ completed: true })
      }
    );
    setStatus(
      result.course_completed
        ? "Lesson complete. You have completed this course!"
        : "Lesson progress saved."
    );
    await showCourseDetails(currentCourseId);
  } catch (error) {
    setStatus(error.message || "Lesson progress could not be saved.", true);
  }
});

courseForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!canManageCourses) return;

  const course = {
    title: courseForm.elements.title.value.trim(),
    description: courseForm.elements.description.value.trim(),
    fieldOfStudy: courseForm.elements.fieldOfStudy.value.trim(),
    skills: courseForm.elements.skills.value.trim()
  };
  const url = editingCourseId
    ? `/api/courses/${editingCourseId}`
    : "/api/courses";
  const method = editingCourseId ? "PUT" : "POST";

  try {
    const result = await requestJson(url, {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(course)
    });
    resetCourseForm();
    setStatus(result.message);
    await loadCourses();
  } catch (error) {
    setStatus(error.message || "Course could not be saved.", true);
  }
});

document.querySelector("#course-cancel").addEventListener("click", resetCourseForm);

lessonForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!canManageCourses || !currentCourseId) return;

  try {
    const result = await requestJson(`/api/admin/courses/${currentCourseId}/lessons`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: lessonForm.elements.title.value.trim() })
    });
    lessonForm.reset();
    setStatus(result.message);
    await showCourseDetails(currentCourseId);
  } catch (error) {
    setStatus(error.message || "Lesson could not be added.", true);
  }
});

enrollmentForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!canManageCourses) return;

  try {
    const result = await requestJson("/api/enrollments", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        email: enrollmentForm.elements.email.value.trim(),
        courseId: Number(courseSelect.value)
      })
    });
    enrollmentForm.reset();
    populateCourseSelect();
    setStatus(result.message);
  } catch (error) {
    setStatus(error.message || "Student could not be enrolled.", true);
  }
});

loadCourses();
