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

const careers = {
  "Front-end Developer": {
    description: "Front-end Developers turn designs into fast, accessible, and responsive digital experiences. This role combines visual implementation, programming, testing, and cross-team collaboration.",
    steps: ["Learn HTML, CSS, and JavaScript fundamentals", "Build responsive projects with React", "Practice testing and accessibility", "Create a polished developer portfolio"]
  },
  "UI/UX Designer": {
    description: "UI/UX Designers research user needs and shape clear, engaging digital experiences. The role blends research, interaction design, visual systems, and prototyping.",
    steps: ["Learn design and usability principles", "Practice Figma and prototyping", "Complete user research projects", "Build a case-study portfolio"]
  },
  "Data Analyst": {
    description: "Data Analysts collect, organize, and interpret data to help organizations make informed decisions. This role combines analytical thinking, tools, statistics, and communication.",
    steps: ["Build SQL and spreadsheet foundations", "Learn data visualization tools", "Practice statistical analysis", "Complete an industry data project"]
  }
};

const modal = document.querySelector("#career-modal");
const modalTitle = document.querySelector("#modal-title");
const modalDescription = document.querySelector("#modal-description");
const modalRoadmap = document.querySelector("#modal-roadmap");

const openCareer = (role, focusRoadmap = false) => {
  const career = careers[role];
  modalTitle.textContent = role;
  modalDescription.textContent = career.description;
  modalRoadmap.innerHTML = career.steps.map((step, index) =>
    `<div class="roadmap-step"><b>${index + 1}</b><span>${step}</span></div>`
  ).join("");
  modal.classList.add("open");
  modalRoadmap.hidden = !focusRoadmap;
  document.querySelector("#roadmap-modal-button").textContent =
    focusRoadmap ? "Roadmap Ready" : "View Learning Roadmap →";
};

document.querySelectorAll(".details-button").forEach((button) => {
  button.addEventListener("click", () => openCareer(button.dataset.role));
});

document.querySelectorAll(".roadmap-button").forEach((button) => {
  button.addEventListener("click", () => openCareer(button.dataset.role, true));
});

document.querySelector("#modal-close").addEventListener("click", () => modal.classList.remove("open"));
modal.addEventListener("click", (event) => {
  if (event.target === modal) modal.classList.remove("open");
});

document.querySelector("#roadmap-modal-button").addEventListener("click", () => {
  modalRoadmap.hidden = false;
  document.querySelector("#roadmap-modal-button").textContent = "Roadmap Ready";
});
