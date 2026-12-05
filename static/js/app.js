(() => {
  "use strict";

  const body = document.body;
  const toggles = document.querySelectorAll("[data-sidebar-toggle]");
  const overlay = document.querySelector("[data-sidebar-overlay]");
  const sidebar = document.querySelector("[data-sidebar]");
  const menuButton = document.querySelector(".menu-toggle");
  const closeButton = document.querySelector(".sidebar__close");
  const mobileQuery = window.matchMedia("(max-width: 900px)");
  const desktopQuery = window.matchMedia("(min-width: 901px)");

  const setSidebarOpen = (isOpen, { moveFocus = false } = {}) => {
    body.classList.toggle("nav-open", isOpen);
    toggles.forEach((toggle) => {
      toggle.setAttribute("aria-expanded", String(isOpen));
    });
    if (sidebar) {
      sidebar.inert = mobileQuery.matches && !isOpen;
      sidebar.setAttribute(
        "aria-hidden",
        String(mobileQuery.matches && !isOpen)
      );
    }
    if (moveFocus) {
      (isOpen ? closeButton : menuButton)?.focus();
    }
  };

  setSidebarOpen(false);

  toggles.forEach((toggle) => {
    toggle.addEventListener("click", () => {
      const opening = !body.classList.contains("nav-open");
      setSidebarOpen(opening, { moveFocus: true });
    });
  });

  overlay?.addEventListener("click", () => {
    setSidebarOpen(false, { moveFocus: true });
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && body.classList.contains("nav-open")) {
      setSidebarOpen(false, { moveFocus: true });
    }

    if (event.key === "Tab" && body.classList.contains("nav-open") && sidebar) {
      const items = [...sidebar.querySelectorAll(
        'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
      )].filter((item) => item.getClientRects().length > 0);
      const first = items[0];
      const last = items[items.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last?.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first?.focus();
      }
    }
  });

  desktopQuery.addEventListener("change", (event) => {
    setSidebarOpen(false);
  });

  document.querySelectorAll(".sidebar a").forEach((link) => {
    link.addEventListener("click", () => {
      if (mobileQuery.matches) {
        setSidebarOpen(false);
      }
    });
  });

  document.querySelectorAll("[data-dismiss]").forEach((button) => {
    button.addEventListener("click", () => {
      button.closest("[data-dismissible]")?.remove();
    });
  });

  // Associate visible help and validation messages with their controls.
  document.querySelectorAll(".form-field, .login-field, .sale-line td").forEach((field) => {
    const control = field.querySelector(
      'input:not([type="hidden"]), select, textarea'
    );
    if (!control) return;

    const descriptions = [...field.querySelectorAll(".field-help, .field-error")];
    descriptions.forEach((description, index) => {
      if (!description.id) {
        description.id = `${control.id || "campo"}-ayuda-${index + 1}`;
      }
    });
    if (descriptions.length) {
      const existing = (control.getAttribute("aria-describedby") || "")
        .split(/\s+/)
        .filter(Boolean);
      control.setAttribute(
        "aria-describedby",
        [...new Set([...existing, ...descriptions.map((item) => item.id)])].join(" ")
      );
    }
    if (field.querySelector(".field-error")) {
      control.setAttribute("aria-invalid", "true");
    }
  });

  // Give repeated table-form fields a meaningful name based on their column.
  const labelSaleLine = (row) => {
    const rowIndex = [...row.parentElement.children].indexOf(row) + 1;
    row.querySelectorAll('input:not([type="hidden"]), select, textarea').forEach((control) => {
      if (control.labels?.length || control.hasAttribute("aria-label")) return;
      const cell = control.closest("td");
      const column = cell?.cellIndex;
      const heading = row.closest("table")?.querySelectorAll("thead th")[column];
      const label = heading?.textContent.trim() || "Campo";
      const detail = control.type === "checkbox" ? "quitar producto" : label;
      control.setAttribute("aria-label", `${detail}, línea ${rowIndex}`);
    });
  };
  document.querySelectorAll(".sale-lines tbody tr").forEach(labelSaleLine);
  document.querySelectorAll(".sale-lines tbody").forEach((rows) => {
    new MutationObserver((changes) => {
      changes.forEach((change) => {
        change.addedNodes.forEach((node) => {
          if (node instanceof HTMLTableRowElement) labelSaleLine(node);
        });
      });
    }).observe(rows, { childList: true });
  });

  window.setTimeout(() => {
    document
      .querySelectorAll(
        ".alert--success[data-dismissible], .alert--info[data-dismissible]"
      )
      .forEach((alert) => {
        alert.classList.add("is-hidden");
        window.setTimeout(() => alert.remove(), 220);
      });
  }, 6000);
})();
