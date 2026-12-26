// Progressive enhancements for the Disaster Relief Resource Finder.
document.documentElement.classList.add("js-enabled");

document.addEventListener("DOMContentLoaded", () => {
  // Dismissible flash alerts
  document.querySelectorAll(".flash-close").forEach((button) => {
    button.addEventListener("click", () => {
      const alert = button.closest(".flash");
      if (alert) {
        alert.remove();
      }
    });
  });

  // One-click real-time status updates
  document.querySelectorAll('select[data-autosubmit="true"]').forEach((select) => {
    select.addEventListener("change", () => {
      if (select.form) {
        select.form.submit();
      }
    });
  });

  // Confirmation prompt before removing a resource
  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      const message = form.getAttribute("data-confirm");
      if (message && !window.confirm(message)) {
        event.preventDefault();
      }
    });
  });
});
