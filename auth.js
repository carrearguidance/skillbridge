const form = document.querySelector("#registration-form");
const statusMessage = document.querySelector("#registration-status");

const setError = (field, message) => {
  field.classList.toggle("invalid", Boolean(message));
  field.closest(".form-field").querySelector(".field-error").textContent = message;
};

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const name = form.elements.studentName;
  const email = form.elements.email;
  const phone = form.elements.phone;
  const password = form.elements.password;
  const confirmPassword = form.elements.confirmPassword;
  const educationLevel = form.elements.educationLevel;
  const fieldOfStudy = form.elements.fieldOfStudy;

  setError(name, name.value.trim() ? "" : "Please enter your name.");
  setError(email, email.validity.valid ? "" : "Please enter a valid email address.");
  const phoneDigits = phone.value.replace(/\D/g, "");
  const phoneValid = /^\+?[0-9][0-9\s().-]*$/.test(phone.value.trim()) && phoneDigits.length >= 7 && phoneDigits.length <= 15;
  setError(phone, phoneValid ? "" : "Please enter a valid phone number.");
  setError(password, password.value.length >= 8 ? "" : "Password must be at least 8 characters.");
  setError(confirmPassword, confirmPassword.value === password.value && confirmPassword.value ? "" : "Passwords do not match.");
  setError(educationLevel, educationLevel.value ? "" : "Please select an education level.");
  setError(fieldOfStudy, fieldOfStudy.value.trim() ? "" : "Please enter your field of study.");

  const fields = [name, email, phone, password, confirmPassword, educationLevel, fieldOfStudy];
  if (fields.some((field) => field.classList.contains("invalid"))) return;

  const button = form.querySelector(".register-button");
  statusMessage.textContent = "";
  button.disabled = true;
  button.textContent = "Registering...";

  try {
    const response = await fetch("/api/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        studentName: name.value.trim(),
        email: email.value.trim(),
        phone: phone.value.trim(),
        password: password.value,
        educationLevel: educationLevel.value,
        fieldOfStudy: fieldOfStudy.value.trim()
      })
    });
    const result = await response.json();

    if (!response.ok) {
      const fieldByName = { studentName: name, email, phone, password, educationLevel, fieldOfStudy };
      if (result.field && fieldByName[result.field]) {
        setError(fieldByName[result.field], result.error);
      } else {
        statusMessage.textContent = result.error || "Registration could not be completed.";
      }
      button.disabled = false;
      button.innerHTML = "Register <span>→</span>";
      return;
    }

    button.textContent = "Registration successful ✓";
    localStorage.setItem("skillbridgeStudentName", name.value.trim());
    window.setTimeout(() => {
      window.location.href = "dashboard.html";
    }, 700);
  } catch {
    statusMessage.textContent = "Unable to reach the registration service. Please try again.";
    button.disabled = false;
    button.innerHTML = "Register <span>→</span>";
  }
});
