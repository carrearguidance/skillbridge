const form = document.querySelector("#registration-form");

const setError = (field, message) => {
  field.classList.toggle("invalid", Boolean(message));
  field.closest(".form-field").querySelector(".field-error").textContent = message;
};

form.addEventListener("submit", (event) => {
  event.preventDefault();
  let valid = true;

  const name = form.elements.studentName;
  const email = form.elements.email;
  const password = form.elements.password;
  const confirmPassword = form.elements.confirmPassword;
  const educationLevel = form.elements.educationLevel;
  const fieldOfStudy = form.elements.fieldOfStudy;

  setError(name, name.value.trim() ? "" : "Please enter your name.");
  setError(email, email.validity.valid ? "" : "Please enter a valid email address.");
  setError(password, password.value.length >= 8 ? "" : "Password must be at least 8 characters.");
  setError(confirmPassword, confirmPassword.value === password.value && confirmPassword.value ? "" : "Passwords do not match.");
  setError(educationLevel, educationLevel.value ? "" : "Please select an education level.");
  setError(fieldOfStudy, fieldOfStudy.value.trim() ? "" : "Please enter your field of study.");

  [name, email, password, confirmPassword, educationLevel, fieldOfStudy].forEach((field) => {
    if (field.classList.contains("invalid")) valid = false;
  });

  if (valid) {
    const button = form.querySelector(".register-button");
    button.textContent = "Registration successful ✓";
    button.disabled = true;
    localStorage.setItem("skillbridgeStudentName", name.value.trim());
    window.setTimeout(() => {
      window.location.href = "dashboard.html";
    }, 700);
  }
});
