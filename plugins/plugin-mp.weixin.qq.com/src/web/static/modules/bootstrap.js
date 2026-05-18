import { apiRequest } from "../core/http.js";
import { ACTIVE_SECTION_KEY } from "../core/session.js";
import { parseJsonMaybe } from "../core/utils.js";
import { createStyleCoordinator } from "../components/style-coordinator.js";
import { createAccountPanel } from "./account-panel.js";
import { createArticlePanel } from "./article-panel.js";
import { createSettingsPanel } from "./settings-panel.js";
import { createLoginPanel } from "./login-panel.js";
import { createPublishPanel } from "./publish-panel.js";
import { createOpenApiPanel } from "./openapi-panel.js";
import { createNavigation } from "./navigation.js";

function collectElements() {
  return {
    persistBadge: document.getElementById("persistBadge"),
    sessionBadge: document.getElementById("sessionBadge"),
    persistPath: document.getElementById("persistPath"),
    settingsResult: document.getElementById("settingsResult"),
    loginResult: document.getElementById("loginResult"),
    publishResult: document.getElementById("publishResult"),
    quotaResult: document.getElementById("quotaResult"),
    accountActiveResult: document.getElementById("accountActiveResult"),
    accountSchemaResult: document.getElementById("accountSchemaResult"),
    accountSessionsResult: document.getElementById("accountSessionsResult"),
    articleRecordsResult: document.getElementById("articleRecordsResult"),
    draftRecordsResult: document.getElementById("draftRecordsResult"),
    assetRecordsResult: document.getElementById("assetRecordsResult"),
    loginStatus: document.getElementById("loginStatus"),
    loginStatusText: document.getElementById("loginStatusText"),
    qrImage: document.getElementById("qrImage"),
    pageImage: document.getElementById("pageImage"),
    marktransFrame: document.getElementById("marktransFrame"),
    marktransFrameShell: document.getElementById("marktransFrameShell"),
    openMarktransNewTabBtn: document.getElementById("openMarktransNewTabBtn"),
    openApiCatalog: document.getElementById("openApiCatalog"),
    catalogSearch: document.getElementById("catalogSearch"),
    marktransStyleId: document.getElementById("marktransStyleId"),
    currentMarktransStyleSelect: document.getElementById("currentMarktransStyleSelect"),
    sidebar: document.getElementById("sidebar"),
    sidebarOverlay: document.getElementById("sidebarOverlay"),
    menuToggle: document.getElementById("menuToggle"),
    topbarTitle: document.getElementById("topbarTitle"),
    sectionPanels: Array.from(document.querySelectorAll("[data-section-panel]")),
    sectionNavItems: Array.from(document.querySelectorAll("[data-section-target]")),
  };
}

export function bootstrapConsole() {
  const elements = collectElements();
  const state = {
    loginPollTimer: null,
    cachedMarktransStyles: [],
    activeMarktransStyle: {},
    preferredSettingsStyleId: 0,
    preferredPublishStyleId: 0,
    publishStyleDirty: false,
    loadedSections: new Set(),
  };

  const publishResultPanelProxy = {
    set(value) {
      elements.publishResult.textContent = typeof value === "string" ? value : JSON.stringify(value, null, 2);
    },
  };

  const styleCoordinator = createStyleCoordinator({
    elements,
    state,
    apiRequest,
    publishResultPanel: publishResultPanelProxy,
  });

  const settingsPanel = createSettingsPanel({
    elements,
    state,
    apiRequest,
    styleCoordinator,
  });

  const accountPanel = createAccountPanel({
    elements,
    apiRequest,
  });

  const loginPanel = createLoginPanel({
    elements,
    state,
    apiRequest,
    saveRuntimeSessionSettings: settingsPanel.saveRuntimeSessionSettings,
    runtimePayload: settingsPanel.runtimePayload,
  });

  const publishPanel = createPublishPanel({
    elements,
    apiRequest,
    saveRuntimeSessionSettings: settingsPanel.saveRuntimeSessionSettings,
    runtimePayload: settingsPanel.runtimePayload,
    resolvePublishStyleId: styleCoordinator.resolvePublishStyleId,
    refreshActiveMarktransStyle: styleCoordinator.refreshActiveMarktransStyle,
    parseJsonMaybe,
  });

  const articlePanel = createArticlePanel({
    elements,
    apiRequest,
  });

  const openApiPanel = createOpenApiPanel({
    elements,
    apiRequest,
    saveRuntimeSessionSettings: settingsPanel.saveRuntimeSessionSettings,
    runtimePayload: settingsPanel.runtimePayload,
  });

  const navigation = createNavigation({
    elements,
    refreshActiveMarktransStyle: styleCoordinator.refreshActiveMarktransStyle,
    onSectionEnter(sectionName) {
      if (sectionName !== "login") {
        loginPanel.stopLoginPolling();
      }

      if (state.loadedSections.has(sectionName)) {
        return;
      }

      state.loadedSections.add(sectionName);
      if (sectionName === "account") {
        accountPanel.refreshSchema();
        accountPanel.refreshSessions();
      } else if (sectionName === "metrics") {
        openApiPanel.refreshCatalog();
      }
    },
  });

  styleCoordinator.bindEvents();
  settingsPanel.bindEvents();
  accountPanel.bindEvents();
  loginPanel.bindEvents();
  publishPanel.bindEvents();
  articlePanel.bindEvents();
  openApiPanel.bindEvents();
  navigation.bindEvents();

  navigation.setActiveSection(sessionStorage.getItem(ACTIVE_SECTION_KEY) || "settings");
  settingsPanel.loadPersistedSettings();
}
