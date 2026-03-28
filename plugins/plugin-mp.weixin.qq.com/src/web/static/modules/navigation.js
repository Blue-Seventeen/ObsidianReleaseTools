import { ACTIVE_SECTION_KEY } from "../core/session.js";

export function createNavigation({ elements, refreshActiveMarktransStyle, onSectionEnter }) {
  function setActiveSection(sectionName) {
    const target = sectionName || "settings";
    elements.sectionPanels.forEach((panel) => {
      panel.hidden = panel.getAttribute("data-section-panel") !== target;
    });

    elements.sectionNavItems.forEach((button) => {
      const isActive = button.getAttribute("data-section-target") === target;
      button.classList.toggle("is-active", isActive);
    });

    if (target === "publish") {
      refreshActiveMarktransStyle();
    }

    if (target === "marktrans" && elements.marktransFrameShell) {
      const frameReady = elements.marktransFrame?.dataset.ready === "true";
      elements.marktransFrameShell.classList.toggle("is-loading", !frameReady);
    }

    sessionStorage.setItem(ACTIVE_SECTION_KEY, target);
    if (typeof onSectionEnter === "function") {
      onSectionEnter(target);
    }
  }

  function bindEvents() {
    elements.sectionNavItems.forEach((button) => {
      button.addEventListener("click", () => {
        setActiveSection(button.getAttribute("data-section-target"));
      });
    });

    if (elements.marktransFrame) {
      elements.marktransFrame.dataset.ready = "false";
      elements.marktransFrame.addEventListener("load", () => {
        elements.marktransFrame.dataset.ready = "true";
        if (elements.marktransFrameShell) {
          elements.marktransFrameShell.classList.remove("is-loading");
        }
        const activePanel = elements.sectionPanels.find((panel) => !panel.hidden);
        if (activePanel?.getAttribute("data-section-panel") !== "publish") {
          return;
        }
        refreshActiveMarktransStyle();
      });
    }

    if (elements.openMarktransNewTabBtn) {
      elements.openMarktransNewTabBtn.addEventListener("click", () => {
        window.open("/workbench", "_blank", "noopener,noreferrer");
      });
    }
  }

  return {
    bindEvents,
    setActiveSection,
  };
}
