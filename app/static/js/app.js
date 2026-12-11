function getCsrfToken() {
  const meta = document.querySelector('meta[name="csrf-token"]');
  return meta ? meta.getAttribute("content") : "";
}

async function apiFetch(url, options = {}) {
  const headers = Object.assign(
    {
      "Content-Type": "application/json",
      "X-CSRFToken": getCsrfToken(),
    },
    options.headers || {}
  );

  const response = await fetch(url, Object.assign({}, options, { headers }));
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error || "Request failed.");
  }
  return data;
}

function showToast(message, type = "success") {
  const container = document.getElementById("toast-container");
  if (!container) return;
  const el = document.createElement("div");
  el.className = `alert alert-${type}`;
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => el.remove(), 4000);
}

document.addEventListener("DOMContentLoaded", () => {
  // Mobile sidebar toggle
  const menuBtn = document.getElementById("mobileMenuBtn");
  const sidebar = document.getElementById("sidebar");
  if (menuBtn && sidebar) {
    menuBtn.addEventListener("click", () => sidebar.classList.toggle("open"));
  }

  // Theme toggle
  const themeBtn = document.getElementById("themeToggleBtn");
  if (themeBtn) {
    themeBtn.addEventListener("click", async () => {
      const html = document.documentElement;
      const nextTheme = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
      html.setAttribute("data-theme", nextTheme);
      localStorage.setItem("theme", nextTheme);
      const icon = themeBtn.querySelector("i");
      if (icon) {
        icon.className = nextTheme === "dark" ? "fa-solid fa-sun" : "fa-solid fa-moon";
      }
      try {
        await apiFetch("/api/settings/theme", {
          method: "POST",
          body: JSON.stringify({ theme: nextTheme }),
        });
      } catch (_) {
        // Ignore if user is on an unauthenticated page
      }
    });
  }

  // Notification dropdown
  const notifBtn = document.getElementById("notifBtn");
  const notifDropdown = document.getElementById("notifDropdown");
  const markAllBtn = document.getElementById("markAllReadBtn");
  if (notifBtn && notifDropdown) {
    notifBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      notifDropdown.classList.toggle("open");
    });
    document.addEventListener("click", () => notifDropdown.classList.remove("open"));
    notifDropdown.addEventListener("click", (e) => e.stopPropagation());
  }
  if (markAllBtn) {
    markAllBtn.addEventListener("click", async () => {
      try {
        await apiFetch("/api/notifications/read-all", { method: "POST" });
        document.querySelectorAll(".notif-item.unread").forEach((el) => el.classList.remove("unread"));
        const badge = document.getElementById("notifBadge");
        if (badge) badge.remove();
      } catch (err) {
        showToast(err.message, "danger");
      }
    });
  }
});
