const form = document.querySelector("#login-form");
const statusMessage = document.querySelector("#login-status");

const setError = (field, message) => {
  field.classList.toggle("invalid", Boolean(message));
  field.closest(".form-field").querySelector(".field-error").textContent = message;
};

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const email = form.elements.email;
  const password = form.elements.password;
  setError(email, email.validity.valid ? "" : "Please enter a valid email address.");
  setError(password, password.value ? "" : "Please enter your password.");
  if ([email, password].some((field) => field.classList.contains("invalid"))) return;

  const button = form.querySelector(".register-button");
  statusMessage.textContent = "";
  button.disabled = true;
  button.textContent = "Logging in...";

  try {
    const response = await fetch("/api/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: email.value.trim(), password: password.value })
    });
    const result = await response.json();

    if (!response.ok) {
      statusMessage.textContent = result.error || "Login could not be completed.";
      button.disabled = false;
      button.innerHTML = "Login <span>→</span>";
      return;
    }

    localStorage.setItem("skillbridgeStudentName", result.studentName);
    window.location.href = "dashboard.html";
  } catch {
    statusMessage.textContent = "Unable to reach the login service. Please try again.";
    button.disabled = false;
    button.innerHTML = "Login <span>→</span>";
  }
});
