const sidebar = document.querySelector("#sidebar");
const sidebarToggle = document.querySelector(".sidebar-toggle");

sidebarToggle.addEventListener("click", () => {
  const open = sidebar.classList.toggle("open");
  sidebarToggle.setAttribute("aria-expanded", String(open));
});

const storedName = localStorage.getItem("skillbridgeStudentName");
if (storedName) {
  const firstName = storedName.split(/\s+/)[0];
  const initials = storedName
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toUpperCase();

  document.querySelector("#welcome-name").textContent = firstName;
  document.querySelector("#header-name").textContent = storedName;
  document.querySelector("#profile-name").textContent = storedName;
  document.querySelector("#header-avatar").textContent = initials;
  document.querySelector("#profile-avatar").textContent = initials;
}
