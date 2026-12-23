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
  document.querySelector("#profile-name").textContent = storedName;
  document.querySelector("#profile-photo").textContent = initials;
  document.querySelector("#full-name").value = storedName;
}

const loadProfile = async () => {
  try {
    let response = await fetch("/api/profile", {
      headers: { Accept: "application/json" }
    });
    let result = await response.json();

    if (response.status === 404) {
      response = await fetch("/api/dashboard", {
        headers: { Accept: "application/json" }
      });
      result = await response.json();
    } else if (response.ok && result.student && !result.summary) {
      const profileStudent = result.student;
      response = await fetch("/api/dashboard", {
        headers: { Accept: "application/json" }
      });
      const dashboard = await response.json();
      if (response.ok && dashboard.student) {
        result = {
          ...dashboard,
          student: { ...dashboard.student, ...profileStudent }
        };
      }
    }

    if (response.status === 401) {
      window.location.href = "/login.html";
      return;
    }
    if (!response.ok) {
      throw new Error(result.error || "Profile data could not be loaded.");
    }

    const { student, summary, skill_profile, enrolled_courses, completed_courses } = result;
    const name = student.name || "";
    const initials = name
      .trim()
      .split(/\s+/)
      .slice(0, 2)
      .map((part) => part[0] || "")
      .join("")
      .toUpperCase();

    document.querySelector("#header-name").textContent = name;
    document.querySelector("#header-avatar").textContent = initials;
    document.querySelector("#profile-name").textContent = name;
    document.querySelector("#profile-photo").textContent = initials;
    document.querySelector("#profile-role").textContent = `${student.field_of_study} Student`;
    document.querySelector("#full-name").value = name;
    document.querySelector("#profile-email").value = student.email || "";
    document.querySelector("#education-level").value = student.education_level || "";

    document.querySelector(".identity-stats").children[0].querySelector("strong").textContent =
      skill_profile.length;
    document.querySelector(".identity-stats").children[1].querySelector("strong").textContent =
      summary.enrolled_course_count + summary.completed_course_count;
    document.querySelector(".identity-stats").children[2].querySelector("strong").textContent =
      `${Math.round(summary.overall_progress)}%`;

    localStorage.setItem("skillbridgeStudentName", name);
  } catch (error) {
    document.querySelector("#profile-role").textContent =
      error.message || "Profile data could not be loaded.";
  }
};

loadProfile();

const profileForm = document.querySelector("#profile-form");
const editButton = document.querySelector("#edit-profile");
const cancelButton = document.querySelector("#cancel-profile");
const addSkillButton = document.querySelector("#add-skill");
const editableFields = [...profileForm.querySelectorAll("input, select")];

const setEditing = (editing) => {
  document.body.classList.toggle("editing-profile", editing);
  editableFields.forEach((field) => {
    field.disabled = !editing;
    field.classList.toggle("editing", editing);
  });
  addSkillButton.disabled = !editing;
  document.querySelectorAll(".interest-chip").forEach((chip) => {
    chip.disabled = !editing;
  });
  editButton.textContent = editing ? "Editing Profile" : "✎ Edit Profile";
  editButton.disabled = editing;
};

editButton.addEventListener("click", () => setEditing(true));
cancelButton.addEventListener("click", () => setEditing(false));

profileForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const name = document.querySelector("#full-name").value.trim();
  if (!name) return;

  const initials = name.split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase();
  document.querySelector("#profile-name").textContent = name;
  document.querySelector("#header-name").textContent = name;
  document.querySelector("#profile-photo").textContent = initials;
  document.querySelector("#header-avatar").textContent = initials;
  localStorage.setItem("skillbridgeStudentName", name);
  setEditing(false);
});

document.querySelectorAll(".profile-skill-list").forEach((list) => {
  list.addEventListener("click", (event) => {
    if (event.target.tagName === "BUTTON" && event.target.closest("span")) {
      event.target.closest("span").remove();
    }
  });
});

addSkillButton.addEventListener("click", () => {
  const skill = window.prompt("Enter a skill");
  if (!skill || !skill.trim()) return;
  const chip = document.createElement("span");
  chip.innerHTML = `${skill.trim()} <button type="button" aria-label="Remove ${skill.trim()}">×</button>`;
  document.querySelector("#profile-skills").insertBefore(chip, addSkillButton);
});

document.querySelectorAll(".interest-chip").forEach((chip) => {
  chip.addEventListener("click", () => chip.classList.toggle("active"));
});

document.querySelector("#photo-input").addEventListener("change", (event) => {
  const file = event.target.files[0];
  if (!file) return;
  const photo = document.querySelector("#profile-photo");
  const url = URL.createObjectURL(file);
  photo.innerHTML = `<img src="${url}" alt="Student profile">`;
});
