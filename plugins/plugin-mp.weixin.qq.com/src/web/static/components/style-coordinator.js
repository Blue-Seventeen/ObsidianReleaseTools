import { escapeHtml, parseIntegerMaybe, parseSelectInteger } from "../core/utils.js";

function findMarktransStyle(styles, styleId) {
  return (Array.isArray(styles) ? styles : []).find((style) => Number(style.id) === Number(styleId)) || null;
}

function buildMarktransStyleOptions(styles, activeStyleId, selectedId, includeFollowActive = false) {
  const normalizedStyles = Array.isArray(styles) ? styles : [];
  const options = [];

  if (includeFollowActive) {
    const activeStyle = findMarktransStyle(normalizedStyles, activeStyleId);
    const activeLabel = activeStyle
      ? `${activeStyle.style_name} (#${activeStyle.id})`
      : activeStyleId
        ? `#${activeStyleId}`
        : "当前激活风格";
    const selected = Number(selectedId) === 0 ? ' selected="selected"' : "";
    options.push(`<option value="0"${selected}>跟随当前激活风格：${escapeHtml(activeLabel)}</option>`);
  }

  normalizedStyles.forEach((style) => {
    const selected = Number(style.id) === Number(selectedId) ? ' selected="selected"' : "";
    options.push(`<option value="${style.id}"${selected}>${escapeHtml(style.style_name)} (#${style.id})</option>`);
  });

  return options.join("");
}

export function createStyleCoordinator({ elements, state, apiRequest, publishResultPanel }) {
  function syncPreferredSettingsStyle(styleId) {
    state.preferredSettingsStyleId = parseIntegerMaybe(styleId);
    if (!state.publishStyleDirty) {
      state.preferredPublishStyleId = state.preferredSettingsStyleId;
    }
  }

  function resolvePublishStyleId() {
    return parseSelectInteger(elements.currentMarktransStyleSelect, state.preferredPublishStyleId);
  }

  function fillMarktransStyleOptions(styles, activeStyle = {}) {
    const normalizedStyles = Array.isArray(styles) ? styles : [];
    const resolvedActiveStyle =
      findMarktransStyle(normalizedStyles, activeStyle.id) ||
      normalizedStyles.find((style) => Number(style.is_active) === 1) ||
      null;
    const activeStyleId = Number((resolvedActiveStyle || activeStyle || {}).id) || 0;
    const availableStyleIds = new Set(normalizedStyles.map((style) => Number(style.id)));

    state.cachedMarktransStyles = normalizedStyles;
    state.activeMarktransStyle = resolvedActiveStyle || activeStyle || {};

    state.preferredSettingsStyleId = availableStyleIds.has(Number(state.preferredSettingsStyleId))
      ? state.preferredSettingsStyleId
      : 0;

    if (!state.publishStyleDirty) {
      state.preferredPublishStyleId = state.preferredSettingsStyleId;
    }

    if (Number(state.preferredPublishStyleId) !== 0 && !availableStyleIds.has(Number(state.preferredPublishStyleId))) {
      state.preferredPublishStyleId = activeStyleId;
    }

    if (!normalizedStyles.length) {
      elements.marktransStyleId.innerHTML = '<option value="0">跟随当前激活风格</option>';
      elements.currentMarktransStyleSelect.innerHTML = '<option value="0">跟随当前激活风格</option>';
      elements.marktransStyleId.value = "0";
      elements.currentMarktransStyleSelect.value = "0";
      return;
    }

    elements.marktransStyleId.innerHTML = buildMarktransStyleOptions(
      normalizedStyles,
      activeStyleId,
      state.preferredSettingsStyleId,
      true,
    );
    elements.currentMarktransStyleSelect.innerHTML = buildMarktransStyleOptions(
      normalizedStyles,
      activeStyleId,
      state.preferredPublishStyleId,
      true,
    );

    elements.marktransStyleId.value = String(state.preferredSettingsStyleId);
    elements.currentMarktransStyleSelect.value = String(state.preferredPublishStyleId);
  }

  async function refreshActiveMarktransStyle(force = false) {
    if (!force && state.cachedMarktransStyles.length) {
      fillMarktransStyleOptions(state.cachedMarktransStyles, state.activeMarktransStyle || {});
      return state.activeMarktransStyle || {};
    }

    try {
      const [styles, activeStyle] = await Promise.all([
        apiRequest("/api/style/list", { method: "GET" }),
        apiRequest("/api/style/active", { method: "GET" }),
      ]);
      fillMarktransStyleOptions(styles, activeStyle);
      return activeStyle;
    } catch (error) {
      const errorOption = `<option value="">读取失败: ${escapeHtml(error.message)}</option>`;
      elements.marktransStyleId.innerHTML = errorOption;
      elements.currentMarktransStyleSelect.innerHTML = errorOption;
      return {};
    }
  }

  async function activateMarktransStyle(styleId) {
    const data = await apiRequest("/api/style/activate", {
      method: "POST",
      body: JSON.stringify({ id: Number(styleId) }),
    });
    await refreshActiveMarktransStyle(true);
    return data.active_style || {};
  }

  function bindEvents() {
    elements.marktransStyleId.addEventListener("change", () => {
      state.preferredSettingsStyleId = parseSelectInteger(elements.marktransStyleId, 0);
      if (!state.publishStyleDirty) {
        state.preferredPublishStyleId = state.preferredSettingsStyleId;
        elements.currentMarktransStyleSelect.value = String(state.preferredPublishStyleId);
      }
    });

    elements.currentMarktransStyleSelect.addEventListener("change", async (event) => {
      const selectedStyleId = parseIntegerMaybe(event.target.value);
      state.preferredPublishStyleId = selectedStyleId;
      state.publishStyleDirty = true;

      try {
        if (selectedStyleId <= 0) {
          const activeStyle = await refreshActiveMarktransStyle();
          publishResultPanel.set({
            ok: true,
            message: "发布中心已切换为跟随当前激活风格",
            active_marktrans_style: activeStyle,
          });
          return;
        }

        const activeStyle = await activateMarktransStyle(selectedStyleId);
        publishResultPanel.set({
          ok: true,
          message: "已切换发布中心当前转换样式",
          marktrans_style_id: selectedStyleId,
          active_marktrans_style: activeStyle,
        });
      } catch (error) {
        publishResultPanel.set(error.message);
      }
    });
  }

  return {
    syncPreferredSettingsStyle,
    resolvePublishStyleId,
    refreshActiveMarktransStyle,
    activateMarktransStyle,
    bindEvents,
  };
}
