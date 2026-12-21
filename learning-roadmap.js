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

document.querySelectorAll(".level-heading").forEach((heading) => {
  heading.addEventListener("click", () => {
    const courses = heading.nextElementSibling;
    const expanded = heading.getAttribute("aria-expanded") === "true";
    heading.setAttribute("aria-expanded", String(!expanded));
    courses.classList.toggle("collapsed", expanded);
    heading.querySelector(".level-chevron").textContent = expanded ? "⌄" : "⌃";
  });
});

document.querySelectorAll(".course-action").forEach((button) => {
  button.addEventListener("click", () => {
    if (button.textContent.trim() === "Continue") {
      button.textContent = "Opening...";
    } else if (button.textContent.trim() === "Start") {
      button.textContent = "Started";
      button.disabled = true;
    }
  });
});

document.querySelector("#start-next").addEventListener("click", (event) => {
  event.currentTarget.innerHTML = "Course Added <b>✓</b>";
  event.currentTarget.disabled = true;
});
