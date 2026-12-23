const sidebar = document.querySelector("#sidebar");
const sidebarToggle = document.querySelector(".sidebar-toggle");
const adminStatus = document.querySelector("#admin-status");
const studentSearchForm = document.querySelector("#student-search-form");
const studentSearch = document.querySelector("#student-search");
const pageSize = 50;
let currentPage = 1;
let totalStudents = 0;

sidebarToggle.addEventListener("click", () => {
  const open = sidebar.classList.toggle("open");
  sidebarToggle.setAttribute("aria-expanded", String(open));
});

const requestJson = async (url) => {
  const response = await fetch(url, { headers: { Accept: "application/json" } });
  const result = await response.json();
  if (response.status === 401) {
    window.location.href = "/login.html";
    throw new Error("Please sign in again.");
  }
  if (!response.ok) throw new Error(result.error || "Admin data could not be loaded.");
  return result;
};

const setError = (error) => {
  adminStatus.textContent = error.message || "Admin data could not be loaded.";
};

const formatDate = (value) => {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? "—"
    : new Intl.DateTimeFormat("en-US", { dateStyle: "medium" }).format(date);
};

const setCell = (row, value) => {
  const cell = document.createElement("td");
  cell.textContent = value === null || value === undefined || value === "" ? "—" : String(value);
  row.append(cell);
};

const loadSummary = async () => {
  const data = await requestJson("/api/admin/dashboard");
  document.querySelector("#admin-student-count").textContent = data.total_students;
  document.querySelector("#admin-course-count").textContent = data.total_courses;
  document.querySelector("#admin-enrollment-count").textContent = data.total_enrollments;
};

const loadStudents = async () => {
  const query = new URLSearchParams({
    q: studentSearch.value.trim(),
    page: String(currentPage)
  });
  const data = await requestJson(`/api/admin/students?${query}`);
  totalStudents = data.total;
  const body = document.querySelector("#student-table-body");
  body.replaceChildren();

  if (!data.students.length) {
    const row = document.createElement("tr");
    const cell = document.createElement("td");
    cell.colSpan = 6;
    cell.textContent = "No students found.";
    row.append(cell);
    body.append(row);
  } else {
    data.students.forEach((student) => {
      const row = document.createElement("tr");
      setCell(row, student.name);
      setCell(row, student.email);
      setCell(row, student.phone);
      setCell(row, student.education_level);
      setCell(row, student.field_of_study);
      setCell(row, formatDate(student.created_at));
      body.append(row);
    });
  }

  const pageCount = Math.max(1, Math.ceil(totalStudents / pageSize));
  document.querySelector("#student-page-label").textContent =
    `${totalStudents} students · Page ${currentPage} of ${pageCount}`;
  document.querySelector("#student-page-prev").disabled = currentPage <= 1;
  document.querySelector("#student-page-next").disabled = currentPage >= pageCount;
};

const loadProgress = async () => {
  const data = await requestJson("/api/admin/learning-progress");
  document.querySelector("#admin-progress-count").textContent = data.records.length;
  const body = document.querySelector("#progress-table-body");
  body.replaceChildren();
  if (!data.records.length) {
    const row = document.createElement("tr");
    const cell = document.createElement("td");
    cell.colSpan = 6;
    cell.textContent = "No learning activity has been recorded yet.";
    row.append(cell);
    body.append(row);
    return;
  }

  data.records.forEach((record) => {
    const row = document.createElement("tr");
    setCell(row, record.student_name);
    setCell(row, record.email);
    setCell(row, record.course_title);
    setCell(row, record.status ? record.status.replace("_", " ") : "Not enrolled");
    setCell(
      row,
      record.progress_percent === null ? "—" : `${record.progress_percent}%`
    );
    setCell(
      row,
      record.assessment_average === null ? "—" : `${record.assessment_average}%`
    );
    body.append(row);
  });
};

studentSearchForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  currentPage = 1;
  try {
    await loadStudents();
    adminStatus.textContent = "";
  } catch (error) {
    setError(error);
  }
});

document.querySelector("#student-page-prev").addEventListener("click", async () => {
  if (currentPage <= 1) return;
  currentPage -= 1;
  try {
    await loadStudents();
  } catch (error) {
    setError(error);
  }
});

document.querySelector("#student-page-next").addEventListener("click", async () => {
  if (currentPage * pageSize >= totalStudents) return;
  currentPage += 1;
  try {
    await loadStudents();
  } catch (error) {
    setError(error);
  }
});

const loadAdminDashboard = async () => {
  try {
    await Promise.all([loadSummary(), loadStudents(), loadProgress()]);
  } catch (error) {
    setError(error);
  }
};

loadAdminDashboard();
