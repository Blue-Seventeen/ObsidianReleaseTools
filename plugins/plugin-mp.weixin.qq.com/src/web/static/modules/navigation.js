import { ACTIVE_SECTION_KEY } from "../core/session.js";

const SECTION_TITLES = {
  settings: "系统设置",
  account: "账号上下文",
  login: "登录管理",
  publish: "发布中心",
  articles: "文章管理",
  metrics: "API 管理",
  marktrans: "MarkTrans 工作台",
};

export function createNavigation({ elements, refreshActiveMarktransStyle, onSectionEnter }) {
  function closeSidebar() {
    elements.sidebar?.classList.remove("is-open");
    elements.sidebarOverlay?.classList.remove("is-visible");
  }

  function openSidebar() {
    elements.sidebar?.classList.add("is-open");
    elements.sidebarOverlay?.classList.add("is-visible");
  }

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

    if (elements.topbarTitle) {
      elements.topbarTitle.textContent = SECTION_TITLES[target] || target;
    }

    closeSidebar();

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

    if (elements.menuToggle) {
      elements.menuToggle.addEventListener("click", openSidebar);
    }

    if (elements.sidebarOverlay) {
      elements.sidebarOverlay.addEventListener("click", closeSidebar);
    }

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
