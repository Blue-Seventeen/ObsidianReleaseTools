(function () {
  const pageKey = document.body.dataset.page || "overview";
  const stateNode = document.getElementById("page-state");
  const pageState = stateNode ? JSON.parse(stateNode.textContent || "{}") : {};
  const mainContent = document.getElementById("main-content");
  const contextTitle = document.getElementById("context-title");
  const contextContent = document.getElementById("context-content");
  const pageTitle = document.getElementById("page-title");
  const pageSubtitle = document.getElementById("page-subtitle");
  const pageActions = document.getElementById("page-actions");
  const toastLayer = document.getElementById("toast-layer");
  const shellRunningCount = document.getElementById("shell-running-count");
  const shellMessageCount = document.getElementById("shell-message-count");
  const navMessagePing = document.getElementById("nav-message-ping");
  const commandPaletteBtn = document.getElementById("command-palette-btn");
  const quickPollBtn = document.getElementById("quick-poll-btn");
  const modalRoot = document.getElementById("modal-root");
  const modalTitle = document.getElementById("modal-title");
  const modalBody = document.getElementById("modal-body");
  const drawerRoot = document.getElementById("drawer-root");
  const drawerTitle = document.getElementById("drawer-title");
  const drawerBody = document.getElementById("drawer-body");
  const commandRoot = document.getElementById("command-root");
  const commandSearch = document.getElementById("command-search");
  const commandList = document.getElementById("command-list");
  const commandCloseBtn = document.getElementById("command-close-btn");
  const state = {
    seenPendingMessageIds: new Set(),
    commands: [],
    pollingTimer: null,
  };

  function escapeHtml(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  function pretty(value) {
    return escapeHtml(typeof value === "string" ? value : JSON.stringify(value, null, 2));
  }

  function showToast(title, body, level = "info") {
    const toast = document.createElement("div");
    toast.className = "toast";
    toast.style.borderColor = level === "error" ? "rgba(255, 123, 123, 0.24)" : "rgba(255, 255, 255, 0.16)";
    toast.innerHTML = `<div class="toast-title">${escapeHtml(title)}</div><div class="toast-body">${escapeHtml(body)}</div>`;
    toastLayer.appendChild(toast);
    setTimeout(() => toast.remove(), 3200);
  }

  async function api(url, options = {}) {
    const response = await fetch(url, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
    const payload = await response.json();
    if (!response.ok || payload.ok === false) {
      throw new Error(payload?.error?.message || `Request failed: ${response.status}`);
    }
    return payload.data;
  }

  function parseJsonSafe(text) {
    const normalized = String(text || "").trim();
    if (!normalized) return {};
    return JSON.parse(normalized);
  }

  function setActions(buttons) {
    pageActions.innerHTML = "";
    for (const button of buttons) {
      const el = document.createElement("button");
      el.className = `btn ${button.variant || "btn-secondary"}`;
      el.textContent = button.label;
      el.addEventListener("click", button.onClick);
      pageActions.appendChild(el);
    }
  }

  function setContext(title, html) {
    contextTitle.textContent = title;
    contextContent.innerHTML = html;
  }

  function openModal(title, html) {
    modalTitle.textContent = title;
    modalBody.innerHTML = html;
    modalRoot.classList.remove("is-hidden");
    modalRoot.setAttribute("aria-hidden", "false");
  }

  function closeModal() {
    modalRoot.classList.add("is-hidden");
    modalRoot.setAttribute("aria-hidden", "true");
  }

  function openDrawer(title, html) {
    drawerTitle.textContent = title;
    drawerBody.innerHTML = html;
    drawerRoot.classList.remove("is-hidden");
    drawerRoot.setAttribute("aria-hidden", "false");
  }

  function closeDrawer() {
    drawerRoot.classList.add("is-hidden");
    drawerRoot.setAttribute("aria-hidden", "true");
  }

  function openCommandPalette() {
    commandRoot.classList.remove("is-hidden");
    commandRoot.setAttribute("aria-hidden", "false");
    renderCommandList(commandSearch.value || "");
    setTimeout(() => commandSearch.focus(), 10);
  }

  function closeCommandPalette() {
    commandRoot.classList.add("is-hidden");
    commandRoot.setAttribute("aria-hidden", "true");
  }

  function pill(status) {
    const normalized = String(status || "unknown").toLowerCase();
    const color =
      normalized.includes("success") || normalized.includes("loaded") || normalized.includes("active")
        ? "success"
        : normalized.includes("run") || normalized.includes("pending") || normalized.includes("challenge") || normalized.includes("default")
        ? "running"
        : normalized.includes("warning")
        ? "warning"
        : normalized.includes("fail") || normalized.includes("error") || normalized.includes("critical")
        ? "failed"
        : normalized.includes("disable")
        ? "disabled"
        : "pending";
    return `<span class="pill ${color}">${escapeHtml(status)}</span>`;
  }

  function renderTable(headers, rows, clickable = false) {
    if (!rows.length) {
      return `<div class="empty-state">当前没有记录。</div>`;
    }
    return `
      <div class="scroll-area">
        <table>
          <thead><tr>${headers.map((header) => `<th>${escapeHtml(header)}</th>`).join("")}</tr></thead>
          <tbody>
            ${rows
              .map((row) => {
                const cells = row.columns.map((cell) => `<td>${cell}</td>`).join("");
                const rowClass = row.isSelected ? "is-selected" : "";
                if (clickable && row.href) {
                  return `<tr class="${rowClass}" onclick="window.location.href='${row.href}'">${cells}</tr>`;
                }
                return `<tr class="${rowClass}">${cells}</tr>`;
              })
              .join("")}
          </tbody>
        </table>
      </div>
    `;
  }

  function renderInput(name, label, value = "") {
    return `
      <div class="form-field">
        <label>${escapeHtml(label)}</label>
        <input name="${escapeHtml(name)}" value="${escapeHtml(value)}">
      </div>
    `;
  }

  function linkButton(href, label, variant = "btn-secondary") {
    return `<a class="btn ${variant}" href="${escapeHtml(href)}">${escapeHtml(label)}</a>`;
  }

  function renderSummaryStrip(items) {
    const visibleItems = (items || []).filter(Boolean);
    if (!visibleItems.length) {
      return "";
    }

    return `
      <section class="summary-strip">
        ${visibleItems
          .map((item) => {
            const tone = item.tone ? `summary-card--${item.tone}` : "";
            const value = item.valueHtml || escapeHtml(item.value ?? 0);
            return `
              <article class="summary-card ${tone}">
                <div class="summary-label">${escapeHtml(item.label)}</div>
                <div class="summary-value">${value}</div>
                ${item.meta ? `<div class="summary-meta">${escapeHtml(item.meta)}</div>` : ""}
              </article>
            `;
          })
          .join("")}
      </section>
    `;
  }

  function formatNumber(value) {
    const numeric = Number(value);
    if (!Number.isFinite(numeric)) {
      return String(value ?? "--");
    }
    return numeric.toLocaleString("zh-CN");
  }

  function formatPercent(value) {
    const numeric = Number(value);
    if (!Number.isFinite(numeric)) {
      return "--";
    }
    const normalized = numeric % 1 === 0 ? numeric.toFixed(0) : numeric.toFixed(1);
    return `${normalized}%`;
  }

  function formatRelativeTime(value) {
    const timestamp = new Date(value || "");
    if (Number.isNaN(timestamp.getTime())) {
      return "刚刚";
    }

    const diff = Math.max(0, Date.now() - timestamp.getTime());
    const minute = 60 * 1000;
    const hour = 60 * minute;
    const day = 24 * hour;

    if (diff < minute) return "刚刚";
    if (diff < hour) return `${Math.floor(diff / minute)} 分钟前`;
    if (diff < day) return `${Math.floor(diff / hour)} 小时前`;
    if (diff < day * 7) return `${Math.floor(diff / day)} 天前`;
    return timestamp.toLocaleDateString("zh-CN", { month: "numeric", day: "numeric" });
  }

  function platformMonogram(label = "") {
    const normalized = String(label || "").trim().replace(/\s+/g, "");
    if (!normalized) return "PL";
    return normalized.length <= 2 ? normalized : normalized.slice(0, 2);
  }

  function renderOverviewMetricCard(metric = {}) {
    const tone = metric.tone || "violet";
    const value =
      metric.valueText ||
      (typeof metric.value === "number" ? formatNumber(metric.value) : String(metric.value ?? "--"));

    return `
      <article class="overview-metric-card overview-metric-card--${escapeHtml(tone)}">
        <div class="overview-metric-head">
          <div class="overview-metric-icon">${escapeHtml(metric.glyph || "•")}</div>
          ${metric.badge ? `<span class="overview-metric-badge">${escapeHtml(metric.badge)}</span>` : ""}
        </div>
        <div class="overview-metric-value">${escapeHtml(value)}</div>
        <div class="overview-metric-label">${escapeHtml(metric.label || "")}</div>
        ${metric.meta ? `<div class="overview-metric-meta">${escapeHtml(metric.meta)}</div>` : ""}
        ${metric.trend ? `<div class="overview-metric-trend overview-metric-trend--${escapeHtml(metric.trendTone || "neutral")}">${escapeHtml(metric.trend)}</div>` : ""}
      </article>
    `;
  }

  function renderOverviewPlatformCard(platform = {}) {
    const tone = platform.accent || "violet";
    const status = platform.status || "idle";
    const percent = Math.max(0, Math.min(100, Number(platform.progress_percent) || 0));
    const tagName = platform.route ? "a" : "article";
    const href = platform.route ? ` href="${escapeHtml(platform.route)}"` : "";

    return `
      <${tagName} class="overview-platform-card overview-platform-card--${escapeHtml(tone)}"${href}>
        <div class="overview-platform-head">
          <div class="overview-platform-mark">${escapeHtml(platformMonogram(platform.platform_label))}</div>
          <div class="overview-platform-copy">
            <div class="overview-platform-name">${escapeHtml(platform.platform_label || "未命名平台")}</div>
            <div class="overview-platform-meta">${escapeHtml(`${platform.account_count ?? 0} 个账号 / ${platform.plugin_count ?? 0} 个插件`)}</div>
          </div>
          <span class="overview-platform-state overview-platform-state--${escapeHtml(status)}">${escapeHtml(platform.status_label || "")}</span>
        </div>
        <div class="overview-platform-stat-value">${escapeHtml(platform.stat_value || "--")}</div>
        <div class="overview-platform-stat-label">${escapeHtml(platform.stat_label || "")}</div>
        <div class="overview-progress">
          <div class="overview-progress-bar"><span style="width:${percent}%"></span></div>
          <div class="overview-progress-meta">${escapeHtml(platform.progress_label || "")}</div>
        </div>
        <div class="overview-platform-foot">${escapeHtml(platform.stat_meta || "")}</div>
      </${tagName}>
    `;
  }

  function renderOverviewActivityItem(item = {}) {
    const kind = item.kind || "info";
    const tagName = item.route ? "a" : "div";
    const href = item.route ? ` href="${escapeHtml(item.route)}"` : "";

    return `
      <${tagName} class="overview-activity-item"${href}>
        <span class="overview-activity-dot overview-activity-dot--${escapeHtml(kind)}"></span>
        <div class="overview-activity-copy">
          <div class="overview-activity-title">${escapeHtml(item.title || "系统动态")}</div>
          <div class="overview-activity-meta">${escapeHtml(item.detail || "")}</div>
        </div>
        <div class="overview-activity-time">${escapeHtml(formatRelativeTime(item.timestamp))}</div>
      </${tagName}>
    `;
  }

  function renderOverviewSignalItem(item = {}) {
    const tone = item.tone || "neutral";
    const tagName = item.route ? "a" : "div";
    const href = item.route ? ` href="${escapeHtml(item.route)}"` : "";

    return `
      <${tagName} class="overview-signal-item"${href}>
        <div class="overview-signal-copy">
          <div class="overview-signal-title">${escapeHtml(item.title || "")}</div>
          <div class="overview-signal-meta">${escapeHtml(item.meta || "")}</div>
        </div>
        ${item.badge ? `<span class="overview-signal-badge overview-signal-badge--${escapeHtml(tone)}">${escapeHtml(item.badge)}</span>` : ""}
      </${tagName}>
    `;
  }

  function platformLabel(platform = "") {
    const normalized = String(platform || "").trim().toLowerCase();
    const labels = {
      "mp.weixin.qq.com": "微信公众号",
      weixin: "微信公众号",
      weixinmp: "微信公众号",
      "zhihu.com": "知乎",
      "zhuanlan.zhihu.com": "知乎",
      "csdn.net": "CSDN",
      "juejin.cn": "稀土掘金",
      juejin: "稀土掘金",
      "xiaohongshu.com": "小红书",
      xhs: "小红书",
      "bilibili.com": "哔哩哔哩",
      bilibili: "哔哩哔哩",
    };
    return labels[normalized] || normalized || "未命名平台";
  }

  function platformTone(platform = "") {
    const label = platformLabel(platform);
    const tones = {
      "微信公众号": "green",
      "知乎": "blue",
      CSDN: "orange",
      "稀土掘金": "cyan",
      "小红书": "pink",
      "哔哩哔哩": "violet",
    };
    return tones[label] || "violet";
  }

  function clampPercent(value) {
    return Math.max(0, Math.min(100, Number(value) || 0));
  }

  function renderProgressLine(value, tone = "violet", meta = "") {
    return `
      <div class="progress-line">
        <div class="progress-line-track">
          <span class="progress-line-fill progress-line-fill--${escapeHtml(tone)}" style="width:${clampPercent(value)}%"></span>
        </div>
        ${meta ? `<div class="progress-line-meta">${escapeHtml(meta)}</div>` : ""}
      </div>
    `;
  }

  function renderSurfaceStatCard(card = {}) {
    const tone = card.tone || "violet";
    const value = card.valueText || (typeof card.value === "number" ? formatNumber(card.value) : String(card.value ?? "--"));
    return `
      <article class="surface-stat-card surface-stat-card--${escapeHtml(tone)}">
        <div class="surface-stat-head">
          <div>
            <div class="surface-stat-label">${escapeHtml(card.label || "")}</div>
            <div class="surface-stat-value">${escapeHtml(value)}</div>
          </div>
          ${card.badge ? `<span class="surface-stat-badge">${escapeHtml(card.badge)}</span>` : ""}
        </div>
        ${card.meta ? `<div class="surface-stat-meta">${escapeHtml(card.meta)}</div>` : ""}
      </article>
    `;
  }

  function renderSurfacePanel(title, copy, body, badge = "") {
    return `
      <section class="surface-panel">
        <div class="surface-panel-header">
          <div>
            <h2 class="surface-panel-title">${escapeHtml(title)}</h2>
            ${copy ? `<div class="surface-panel-copy">${escapeHtml(copy)}</div>` : ""}
          </div>
          ${badge ? `<span class="section-badge">${escapeHtml(badge)}</span>` : ""}
        </div>
        ${body}
      </section>
    `;
  }

  function renderMiniListItem(item = {}) {
    const tagName = item.href ? "a" : "div";
    const href = item.href ? ` href="${escapeHtml(item.href)}"` : "";
    return `
      <${tagName} class="mini-list-item"${href}>
        <div class="mini-list-copy">
          <div class="mini-list-title">${escapeHtml(item.title || "")}</div>
          ${item.meta ? `<div class="mini-list-meta">${escapeHtml(item.meta)}</div>` : ""}
        </div>
        ${item.trailing ? `<div class="mini-list-trailing">${item.trailing}</div>` : ""}
      </${tagName}>
    `;
  }

  function renderTagCloud(tags = [], tone = "violet") {
    const visibleTags = (tags || []).filter(Boolean);
    if (!visibleTags.length) {
      return `<div class="empty-state">暂无可展示标签。</div>`;
    }
    return `
      <div class="tag-cloud">
        ${visibleTags.map((tag) => `<span class="tag-chip tag-chip--${escapeHtml(tone)}">${escapeHtml(tag)}</span>`).join("")}
      </div>
    `;
  }

  function renderHeatmap(rows = []) {
    if (!(rows || []).length) {
      return `<div class="empty-state">暂无热力数据。</div>`;
    }
    return `
      <div class="heatmap-grid">
        ${rows
          .map(
            (row) => `
              <div class="heatmap-row">
                <div class="heatmap-row-label">${escapeHtml(row.label || "")}</div>
                <div class="heatmap-row-cells">
                  ${(row.values || [])
                    .map((value) => {
                      const level = Math.max(1, Math.min(5, Number(value.level) || 1));
                      return `<div class="heatmap-cell heatmap-cell--${level}" title="${escapeHtml(value.label || "")}"></div>`;
                    })
                    .join("")}
                </div>
              </div>
            `
          )
          .join("")}
      </div>
    `;
  }

  function renderBarList(items = []) {
    const visibleItems = (items || []).filter(Boolean);
    if (!visibleItems.length) {
      return `<div class="empty-state">暂无统计数据。</div>`;
    }
    return `
      <div class="bar-list">
        ${visibleItems
          .map(
            (item) => `
              <div class="bar-list-row">
                <div class="bar-list-head">
                  <span class="bar-list-label">${escapeHtml(item.label || "")}</span>
                  <span class="bar-list-value">${escapeHtml(item.valueText || formatNumber(item.value ?? 0))}</span>
                </div>
                <div class="bar-list-track">
                  <span class="bar-list-fill bar-list-fill--${escapeHtml(item.tone || "violet")}" style="width:${clampPercent(item.percent)}%"></span>
                </div>
                ${item.meta ? `<div class="bar-list-meta">${escapeHtml(item.meta)}</div>` : ""}
              </div>
            `
          )
          .join("")}
      </div>
    `;
  }

  function setShellStatus(stats = {}) {
    const runningCount = String(stats.tasks_running ?? stats.running_tasks ?? 0);
    const pendingCount = Number(stats.messages_pending ?? stats.pending_messages ?? 0);
    shellRunningCount.textContent = runningCount;
    shellMessageCount.textContent = String(pendingCount);
    if (navMessagePing) {
      navMessagePing.classList.toggle("is-visible", pendingCount > 0);
    }
  }

  async function refreshShellStatus() {
    try {
      const overview = await api("/api/overview");
      setShellStatus(overview.stats || {});
    } catch (error) {
      // Keep the shell resilient; status badges should not break page rendering.
    }
  }

  async function pollMessagesInBackground(showNotifications = true) {
    try {
      await api("/api/messages/poll", { method: "POST", body: "{}" });
      const payload = await api("/api/messages");
      const messages = payload.messages || [];
      const pendingMessages = messages.filter((message) => message.status === "pending");
      shellMessageCount.textContent = String(pendingMessages.length);
      if (navMessagePing) {
        navMessagePing.classList.toggle("is-visible", pendingMessages.length > 0);
      }

      if (showNotifications) {
        for (const message of pendingMessages) {
          if (state.seenPendingMessageIds.has(message.message_id)) {
            continue;
          }
          state.seenPendingMessageIds.add(message.message_id);
          showToast(message.title || "收到插件消息", message.message || message.message_id, message.level || "info");
        }
      } else {
        for (const message of pendingMessages) {
          state.seenPendingMessageIds.add(message.message_id);
        }
      }
    } catch (error) {
      // Ignore background polling errors to avoid noisy UX on every page.
    }
  }

  function buildCommands() {
    state.commands = [
      {
        name: "刷新当前页面",
        meta: "重新加载当前页面对应的数据",
        run: () => renderPage(),
      },
      {
        name: "打开全局概览",
        meta: "/overview",
        run: () => {
          window.location.href = "/overview";
        },
      },
      {
        name: "打开插件中心",
        meta: "/plugins",
        run: () => {
          window.location.href = "/plugins";
        },
      },
      {
        name: "打开账号管理",
        meta: "/accounts",
        run: () => {
          window.location.href = "/accounts";
        },
      },
      {
        name: "打开资源仓库",
        meta: "/articles",
        run: () => {
          window.location.href = "/articles";
        },
      },
      {
        name: "打开任务队列",
        meta: "/publish",
        run: () => {
          window.location.href = "/publish";
        },
      },
      {
        name: "打开消息中心",
        meta: "/messages",
        run: () => {
          window.location.href = "/messages";
        },
      },
      {
        name: "打开系统设置",
        meta: "/settings",
        run: () => {
          window.location.href = "/settings";
        },
      },
      {
        name: "刷新插件注册表",
        meta: "调用 /api/plugins/refresh",
        run: async () => {
          await api("/api/plugins/refresh", { method: "POST" });
          showToast("插件注册表已刷新", "插件列表与失败信息已更新。");
          renderPage();
        },
      },
      {
        name: "轮询活跃插件消息",
        meta: "调用 /api/messages/poll",
        run: async () => {
          await pollMessagesInBackground(true);
          showToast("消息轮询完成", "已尝试拉取活跃插件的最新消息。");
        },
      },
      {
        name: "扫描仓库文章",
        meta: "调用 /api/articles/scan",
        run: async () => {
          const settings = await api("/api/settings/global");
          if (!settings.vault_path) {
            throw new Error("当前未配置 vault_path，请先进入设置页配置仓库路径。");
          }
          await api("/api/articles/scan", {
            method: "POST",
            body: JSON.stringify({ vault_path: settings.vault_path }),
          });
          showToast("仓库扫描完成", "文章索引已更新。");
          renderPage();
        },
      },
    ];
  }

  function renderCommandList(keyword = "") {
    const normalizedKeyword = String(keyword || "").trim().toLowerCase();
    const visibleCommands = state.commands.filter((command) => {
      if (!normalizedKeyword) return true;
      return (
        command.name.toLowerCase().includes(normalizedKeyword) ||
        String(command.meta || "").toLowerCase().includes(normalizedKeyword)
      );
    });

    if (!visibleCommands.length) {
      commandList.innerHTML = `<div class="empty-state">没有匹配的命令。</div>`;
      return;
    }

    commandList.innerHTML = visibleCommands
      .map(
        (command, index) => `
          <button class="command-item" type="button" data-command-index="${state.commands.indexOf(command)}">
            <div>
              <div class="command-name">${escapeHtml(command.name)}</div>
              <div class="command-meta">${escapeHtml(command.meta || "")}</div>
            </div>
            <span class="pill pending">执行</span>
          </button>
        `
      )
      .join("");

    commandList.querySelectorAll("[data-command-index]").forEach((node) => {
      node.addEventListener("click", async () => {
        const command = state.commands[Number(node.dataset.commandIndex)];
        if (!command) return;
        closeCommandPalette();
        try {
          await command.run();
        } catch (error) {
          showToast("命令执行失败", error.message, "error");
        }
      });
    });
  }

  function renderActionTarget(target = {}) {
    return `
      <div class="detail-list">
        <div class="detail-item"><strong>标题</strong>${escapeHtml(target.title || "未提供")}</div>
        <div class="detail-item"><strong>页面 ID</strong>${escapeHtml(target.page_id || "")}</div>
        <div class="detail-item"><strong>路由</strong>${escapeHtml(target.route || "")}</div>
        <div class="detail-item"><strong>URL</strong>${escapeHtml(target.url || "")}</div>
      </div>
      <div class="inline-actions">
        ${target.route ? `<a class="btn btn-primary" href="${escapeHtml(target.route)}">前往页面</a>` : ""}
        ${target.url ? `<a class="btn btn-secondary" href="${escapeHtml(target.url)}" target="_blank" rel="noreferrer">新标签打开 URL</a>` : ""}
      </div>
    `;
  }

  async function handlePluginActionResult(result) {
    const response = result.response || {};
    const responseData = response.response || response;
    const actionType = responseData.action_type || "open_page";
    const target = responseData.target || {};

    if (actionType === "open_page") {
      if (target.route) {
        window.location.href = target.route;
        return;
      }
      if (target.url) {
        window.open(target.url, "_blank", "noopener,noreferrer");
        return;
      }
      openDrawer(target.title || "插件回调结果", `<pre class="code-block">${pretty(responseData)}</pre>`);
      return;
    }

    if (actionType === "open_modal") {
      openModal(target.title || "插件回调结果", renderActionTarget(target) + `<pre class="code-block">${pretty(responseData)}</pre>`);
      return;
    }

    if (actionType === "open_drawer") {
      openDrawer(target.title || "插件回调结果", renderActionTarget(target) + `<pre class="code-block">${pretty(responseData)}</pre>`);
      return;
    }

    if (actionType === "open_external_url") {
      if (target.url) {
        window.open(target.url, "_blank", "noopener,noreferrer");
        return;
      }
      openDrawer("外部链接结果", `<pre class="code-block">${pretty(responseData)}</pre>`);
      return;
    }

    if (actionType === "call_api") {
      openDrawer("回调执行结果", `<pre class="code-block">${pretty(responseData)}</pre>`);
      return;
    }

    openDrawer("回调执行结果", `<pre class="code-block">${pretty(responseData)}</pre>`);
  }

  async function renderOverview() {
    pageTitle.textContent = "全局概览";
    pageSubtitle.textContent = "实时监控跨平台内容发布状态，优先暴露连接健康度、任务队列与异常信号。";
    setActions([
      { label: "刷新概览", variant: "btn-primary", onClick: renderOverview },
      {
        label: "轮询消息",
        variant: "btn-secondary",
        onClick: async () => {
          await pollMessagesInBackground(true);
          renderOverview();
        },
      },
      {
        label: "扫描仓库",
        variant: "btn-secondary",
        onClick: async () => {
          const settings = await api("/api/settings/global");
          if (!settings.vault_path) {
            throw new Error("当前未配置 vault_path，请先进入设置页配置仓库路径。");
          }
          await api("/api/articles/scan", {
            method: "POST",
            body: JSON.stringify({ vault_path: settings.vault_path }),
          });
          showToast("仓库扫描完成", "文章索引已更新。");
          renderOverview();
        },
      },
    ]);

    const overview = await api("/api/overview");
    const stats = overview.stats || {};
    const health = overview.health || {};
    const platformSummary = overview.platform_summary || [];
    const activityFeed = overview.activity_feed || [];
    const recentTasks = overview.recent_tasks || [];
    const recentMessages = overview.recent_messages || [];
    const recentFailures = overview.recent_failures || [];
    const taskStatusLabel = {
      pending: "排队中",
      running: "运行中",
      waiting_challenge: "待挑战",
      success: "已完成",
      failed: "失败",
    };
    const levelLabel = {
      info: "信息",
      warning: "警告",
      error: "错误",
      critical: "严重",
    };

    const nextFocus = stats.plugin_failures
      ? "先处理插件加载失败项，避免首页状态出现“假可用”。"
      : stats.messages_pending
      ? "优先进入消息页清掉 pending 项，尤其是 challenge 与 error 级消息。"
      : stats.tasks_in_queue
      ? "打开发布页盯住队列任务，确认 challenge、登录和结果回写链路。"
      : "当前没有明显阻塞项，可以继续完善账号接入、仓库扫描与发布配置。";

    const riskCount = (stats.tasks_failed ?? 0) + (stats.messages_critical ?? 0) + (stats.plugin_failures ?? 0);
    const recentTaskSignals = recentTasks.map((task) =>
      renderOverviewSignalItem({
        route: `/publish/${task.task_id}`,
        title: task.task_id || "未命名任务",
        meta: `${task.plugin_id || "unknown-plugin"} · ${task.account_id || "未绑定账号"}`,
        badge: taskStatusLabel[task.status] || task.status || "未知",
        tone:
          task.status === "failed"
            ? "danger"
            : task.status === "success"
            ? "success"
            : task.status === "waiting_challenge"
            ? "warning"
            : "info",
      })
    );
    const recentMessageSignals = recentMessages.map((message) =>
      renderOverviewSignalItem({
        route: `/messages/${message.message_id}`,
        title: message.title || message.message_id || "插件消息",
        meta: `${message.plugin_id || "unknown-plugin"} · ${message.message || "待处理回推消息"}`,
        badge: levelLabel[message.level] || message.level || "信息",
        tone:
          message.level === "critical" || message.level === "error"
            ? "danger"
            : message.level === "warning"
            ? "warning"
            : "info",
      })
    );
    const recentFailureSignals = recentFailures.slice(0, 4).map((failure) =>
      renderOverviewSignalItem({
        route: "/plugins",
        title: failure.error_code || "plugin_load_error",
        meta: failure.message || failure.source_path || "请检查插件目录、缓存副本和 manifest。",
        badge: "失败",
        tone: "danger",
      })
    );

    mainContent.innerHTML = `
      <section class="overview-shell">
        <div class="overview-topbar glass-subtle">
          <div>
            <div class="eyebrow">Realtime Operation Board</div>
            <div class="overview-topbar-title">跨平台发布状态一屏收拢</div>
            <div class="overview-topbar-copy">${escapeHtml(health.detail || "从这里先看连接健康度、任务队列和插件异常。")}</div>
          </div>
          <div class="overview-topbar-side">
            <div class="overview-health-pill overview-health-pill--${escapeHtml(health.status || "healthy")}">
              <span class="overview-health-dot"></span>
              <span>${escapeHtml(health.label || "系统运行正常")}</span>
            </div>
            <div class="overview-health-meta">活跃账号 ${escapeHtml(formatNumber(stats.accounts_active ?? 0))} / ${escapeHtml(formatNumber(stats.accounts_total ?? 0))} · 队列 ${escapeHtml(formatNumber(stats.tasks_in_queue ?? 0))}</div>
          </div>
        </div>

        <section class="overview-metric-grid">
          ${renderOverviewMetricCard({
            glyph: "稿",
            tone: "violet",
            badge: "内容侧",
            value: stats.articles_published ?? 0,
            label: "已发布文章",
            meta: `共跟踪 ${formatNumber(stats.articles_total ?? 0)} 篇文章`,
            trend: stats.articles_total ? "已建立内容追踪索引" : "仓库尚未完成扫描",
            trendTone: stats.articles_total ? "success" : "warning",
          })}
          ${renderOverviewMetricCard({
            glyph: "联",
            tone: "cyan",
            badge: "平台侧",
            value: stats.platforms_connected ?? 0,
            label: "已连接平台",
            meta: `${formatNumber(stats.plugins_loaded ?? 0)} 个插件已接入控制台`,
            trend: stats.plugin_failures ? `${formatNumber(stats.plugin_failures)} 个插件待处理` : "当前没有新的加载失败",
            trendTone: stats.plugin_failures ? "warning" : "success",
          })}
          ${renderOverviewMetricCard({
            glyph: "队",
            tone: "orange",
            badge: "任务侧",
            value: stats.tasks_in_queue ?? 0,
            label: "待处理任务",
            meta: `运行中 ${formatNumber(stats.tasks_running ?? 0)} / 排队中 ${formatNumber(stats.tasks_pending ?? 0)}`,
            trend: stats.tasks_in_queue ? "建议优先盯发布页任务流" : "当前没有阻塞中的任务",
            trendTone: stats.tasks_in_queue ? "warning" : "success",
          })}
          ${renderOverviewMetricCard({
            glyph: "成",
            tone: "green",
            badge: "结果侧",
            valueText: formatPercent(stats.publish_success_rate),
            label: "发布成功率",
            meta: `成功 ${formatNumber(stats.tasks_success ?? 0)} / 失败 ${formatNumber(stats.tasks_failed ?? 0)}`,
            trend: stats.publish_success_rate == null ? "暂无已完成任务样本" : riskCount ? `${formatNumber(riskCount)} 个风险信号待处理` : "当前没有明显风险积压",
            trendTone: riskCount ? "warning" : "success",
          })}
        </section>

        <section class="overview-main-grid">
          <article class="overview-panel">
            <div class="overview-panel-header">
              <div>
                <div class="overview-panel-title">平台连接状态</div>
                <div class="overview-panel-copy">参考运营看板布局，把平台接入、账号激活度和队列压力集中展示。</div>
              </div>
              <span class="section-badge">${escapeHtml(formatNumber(platformSummary.length))} 个平台</span>
            </div>
            <div class="overview-platform-grid">
              ${
                platformSummary.length
                  ? platformSummary.map((platform) => renderOverviewPlatformCard(platform)).join("")
                  : `<div class="empty-state">当前还没有已接入的平台。</div>`
              }
            </div>
          </article>

          <article class="overview-panel">
            <div class="overview-panel-header">
              <div>
                <div class="overview-panel-title">最近动态</div>
                <div class="overview-panel-copy">把任务推进、插件回推和失败信号合并成一条动态流，方便快速巡检。</div>
              </div>
              <span class="section-badge">${escapeHtml(formatNumber(activityFeed.length))} 条</span>
            </div>
            <div class="overview-activity-list">
              ${
                activityFeed.length
                  ? activityFeed.map((item) => renderOverviewActivityItem(item)).join("")
                  : `<div class="empty-state">当前没有新的动态。</div>`
              }
            </div>
          </article>
        </section>

        <section class="overview-detail-grid">
          <article class="overview-panel">
            <div class="overview-panel-header">
              <div>
                <div class="overview-panel-title">任务与消息窗口</div>
                <div class="overview-panel-copy">保留操作视角下最关键的两类列表，直接从概览跳进具体工作流。</div>
              </div>
            </div>
            <div class="overview-subpanel-grid">
              <section class="overview-subpanel">
                <div class="overview-subpanel-title">最近任务</div>
                <div class="overview-signal-list">
                  ${recentTaskSignals.length ? recentTaskSignals.join("") : `<div class="empty-state">当前没有任务记录。</div>`}
                </div>
              </section>
              <section class="overview-subpanel">
                <div class="overview-subpanel-title">待处理消息</div>
                <div class="overview-signal-list">
                  ${recentMessageSignals.length ? recentMessageSignals.join("") : `<div class="empty-state">当前消息队列较干净。</div>`}
                </div>
              </section>
            </div>
          </article>

          <article class="overview-panel">
            <div class="overview-panel-header">
              <div>
                <div class="overview-panel-title">风险与下一步</div>
                <div class="overview-panel-copy">这里承接参考页的“状态判断”作用，明确现在最值得处理的事。</div>
              </div>
            </div>
            <div class="overview-focus-grid">
              <article class="overview-focus-card overview-focus-card--primary">
                <div class="eyebrow">Current State</div>
                <div class="overview-focus-title">${escapeHtml(health.label || "系统运行正常")}</div>
                <div class="overview-focus-copy">${escapeHtml(health.detail || "")}</div>
              </article>
              <article class="overview-focus-card overview-focus-card--warning">
                <div class="eyebrow">Next Move</div>
                <div class="overview-focus-title">下一步建议</div>
                <div class="overview-focus-copy">${escapeHtml(nextFocus)}</div>
              </article>
              <article class="overview-focus-card overview-focus-card--danger">
                <div class="eyebrow">Risk Lens</div>
                <div class="overview-focus-title">${escapeHtml(formatNumber(riskCount))} 个风险信号</div>
                <div class="overview-focus-copy">失败任务、高优先级消息和插件异常都会优先汇总到这里。</div>
              </article>
            </div>
            <section class="overview-subpanel">
              <div class="overview-subpanel-title">最近失败</div>
              <div class="overview-signal-list">
                ${recentFailureSignals.length ? recentFailureSignals.join("") : `<div class="empty-state">当前没有新的失败记录。</div>`}
              </div>
            </section>
          </article>
        </section>

        <section class="overview-action-grid">
          <a class="overview-action-card" href="/plugins">
            <div class="eyebrow">Flow 01</div>
            <div class="overview-action-title">先看插件健康度</div>
            <div class="overview-action-copy">确认平台到底加载了哪些插件、哪些能力可用，以及是否存在目录或缓存冲突。</div>
          </a>
          <a class="overview-action-card" href="/accounts">
            <div class="eyebrow">Flow 02</div>
            <div class="overview-action-title">再看账号与连接</div>
            <div class="overview-action-copy">账号激活态决定任务能否顺利进入队列，也是平台状态卡的核心输入。</div>
          </a>
          <a class="overview-action-card" href="/publish">
            <div class="eyebrow">Flow 03</div>
            <div class="overview-action-title">最后盯发布与 challenge</div>
            <div class="overview-action-copy">发布页适合盯任务主状态，消息页适合处理插件回推的 challenge 与异常细节。</div>
          </a>
        </section>
      </section>
    `;

    setContext(
      "全局概览摘要",
      `
      <div class="detail-list">
        <div class="detail-item"><strong>页面定位</strong>全局概览页聚合平台连接、账号激活度、任务队列与消息桥状态，用来快速判断“现在最该处理什么”。</div>
        <div class="detail-item"><strong>系统判断</strong>${escapeHtml(health.detail || "当前没有明显阻塞项。")}</div>
        <div class="detail-item"><strong>下一步建议</strong>${escapeHtml(nextFocus)}</div>
        <div class="detail-item"><strong>关键数字</strong>已发布文章 ${escapeHtml(formatNumber(stats.articles_published ?? 0))} / 队列任务 ${escapeHtml(formatNumber(stats.tasks_in_queue ?? 0))} / 待处理消息 ${escapeHtml(formatNumber(stats.messages_pending ?? 0))}</div>
      </div>
      <div class="inline-actions">
        ${linkButton("/messages", "去消息页", "btn-primary")}
        ${linkButton("/publish", "去发布页")}
        ${linkButton("/plugins", "去插件页")}
      </div>
    `
    );
  }

  async function renderPlugins() {
    pageTitle.textContent = "插件中心";
    pageSubtitle.textContent = "扩展系统功能，连接更多平台与工具，并统一管理插件状态、能力与配置入口。";
    setActions([
      {
        label: "刷新插件注册表",
        variant: "btn-primary",
        onClick: async () => {
          await api("/api/plugins/refresh", { method: "POST" });
          showToast("插件已刷新", "插件注册表已更新。");
          renderPlugins();
        },
      },
      {
        label: "安装本地插件",
        variant: "btn-secondary",
        onClick: () => {
          openModal(
            "安装本地插件",
            `
            <div class="detail-list">
              <div class="detail-item"><strong>当前阶段</strong>前端已经预留了安装入口，后续可以直接对接本地 zip / 目录安装流程。</div>
              <div class="detail-item"><strong>现在可用的方式</strong>可以先把插件放进扫描目录，然后点击“刷新插件注册表”重新加载。</div>
            </div>
            <div class="inline-actions">
              <button class="btn btn-secondary" id="plugin-install-close-btn" type="button">关闭</button>
            </div>
          `
          );
          document.getElementById("plugin-install-close-btn").addEventListener("click", closeModal);
        },
      },
    ]);

    const snapshot = await api("/api/plugins");
    const plugins = snapshot.plugins || [];
    const selectedPluginId = pageState.plugin_id || (plugins[0] && plugins[0].plugin_id);
    const detail = selectedPluginId ? await api(`/api/plugins/${selectedPluginId}`) : null;
    const disabledCount = plugins.filter((plugin) => plugin.status === "disabled").length;
    const loadedCount = plugins.filter((plugin) => plugin.status === "loaded").length;
    const selectedSummary = plugins.find((plugin) => plugin.plugin_id === selectedPluginId) || plugins[0] || {};
    const installedCards = plugins.slice(0, 4).map((plugin) => {
      const capabilities = Object.keys(plugin.capabilities || {});
      return `
        <article class="plugin-hub-card plugin-hub-card--${escapeHtml(platformTone(plugin.platform))}">
          <div class="plugin-hub-card-head">
            <div class="plugin-hub-icon">${escapeHtml(platformMonogram(platformLabel(plugin.platform)))}</div>
            <span class="overview-signal-badge overview-signal-badge--${plugin.status === "loaded" ? "success" : plugin.status === "disabled" ? "neutral" : "warning"}">${escapeHtml(plugin.status === "loaded" ? "运行中" : plugin.status)}</span>
          </div>
          <div class="plugin-hub-title">${escapeHtml(plugin.name || plugin.plugin_id)}</div>
          <div class="plugin-hub-copy">${escapeHtml(platformLabel(plugin.platform))} · ${escapeHtml(plugin.version || "v1.0.0")}</div>
          <div class="plugin-hub-tags">
            ${capabilities.slice(0, 3).map((name) => `<span class="tag-chip tag-chip--${escapeHtml(platformTone(plugin.platform))}">${escapeHtml(name)}</span>`).join("")}
          </div>
          <div class="plugin-hub-foot">
            <span>${escapeHtml(plugin.source_type || "directory")}</span>
            <a href="/plugins/${escapeHtml(plugin.plugin_id)}">查看配置</a>
          </div>
        </article>
      `;
    });
    const marketplaceCards = [
      ...plugins.map((plugin) => ({
        title: plugin.name || plugin.plugin_id,
        tone: platformTone(plugin.platform),
        category: platformLabel(plugin.platform),
        meta: `${plugin.version || "v1.0.0"} · ${plugin.status === "loaded" ? "已安装" : plugin.status}`,
        action: plugin.plugin_id === selectedPluginId ? "当前选中" : "查看详情",
        route: `/plugins/${plugin.plugin_id}`,
      })),
      {
        title: "数据抓取增强包",
        tone: "cyan",
        category: "推荐扩展",
        meta: "用于补充平台指标与趋势采集",
        action: "待接后端",
      },
      {
        title: "封面图资产同步",
        tone: "orange",
        category: "资源处理",
        meta: "同步本地附件到目标平台草稿箱",
        action: "待接后端",
      },
      {
        title: "内容安全巡检",
        tone: "violet",
        category: "审核工具",
        meta: "发布前自动做风险词与格式检查",
        action: "待接后端",
      },
    ];
    const capabilityRows = plugins.map((plugin, index) => {
      const capabilityCount = Object.keys(plugin.capabilities || {}).length;
      const maxCount = Math.max(...plugins.map((item) => Object.keys(item.capabilities || {}).length), 1);
      return {
        label: plugin.name || plugin.plugin_id,
        valueText: `${capabilityCount} 项`,
        percent: capabilityCount ? Math.round((capabilityCount / maxCount) * 100) : 12,
        tone: platformTone(plugin.platform),
        meta: `${platformLabel(plugin.platform)} · ${plugin.source_type || "directory"}`,
      };
    });

    mainContent.innerHTML = `
      <section class="surface-stat-grid">
        ${renderSurfaceStatCard({ label: "已安装插件", value: plugins.length, meta: `${loadedCount} 个正在运行`, tone: "green", badge: "Installed" })}
        ${renderSurfaceStatCard({ label: "异常插件", value: (snapshot.failures || []).length, meta: snapshot.failures?.length ? "建议优先排查目录与缓存冲突" : "当前没有新的加载失败", tone: snapshot.failures?.length ? "orange" : "cyan", badge: "Health" })}
        ${renderSurfaceStatCard({ label: "已禁用", value: disabledCount, meta: disabledCount ? "存在人工关闭的插件" : "当前没有被禁用的插件", tone: disabledCount ? "violet" : "blue", badge: "Status" })}
      </section>

      ${renderSurfacePanel(
        "已安装插件概览",
        "对应参考稿顶部的核心插件区，优先展示当前真正已接入系统的插件。",
        `
        <div class="plugin-hub-grid">
          ${
            installedCards.length
              ? installedCards.join("")
              : `<div class="empty-state">当前还没有已安装插件。</div>`
          }
        </div>
        `
      )}

      <section class="surface-two-col">
        ${renderSurfacePanel(
          "插件市场",
          "保持参考稿里的“市场”概念，已安装插件与待接入扩展统一出现在这里。",
          `
          <div class="market-card-grid">
            ${marketplaceCards
              .map(
                (item) => `
                  <article class="market-card market-card--${escapeHtml(item.tone || "violet")}">
                    <div class="market-card-head">
                      <span class="market-card-category">${escapeHtml(item.category || "插件")}</span>
                      <span class="market-card-action">${escapeHtml(item.action || "查看")}</span>
                    </div>
                    <div class="market-card-title">${escapeHtml(item.title || "")}</div>
                    <div class="market-card-meta">${escapeHtml(item.meta || "")}</div>
                    ${item.route ? `<a class="market-card-link" href="${escapeHtml(item.route)}">进入配置</a>` : `<span class="market-card-link market-card-link--muted">等待接口接入</span>`}
                  </article>
                `
              )
              .join("")}
          </div>
          `
        )}

        ${renderSurfacePanel(
          "能力覆盖",
          "按能力声明粗略观察每个插件的扩展深度，便于后续接市场筛选与排序。",
          renderBarList(capabilityRows),
          `${formatNumber(plugins.length)} 个插件`
        )}
      </section>

      <section class="surface-two-col">
        ${renderSurfacePanel(
          "插件清单",
          "保留表格视角，方便核对来源、版本、平台和当前状态。",
          renderTable(
            ["名称", "平台", "状态", "版本", "来源"],
            plugins.map((plugin) => ({
              href: `/plugins/${plugin.plugin_id}`,
              columns: [plugin.name || plugin.plugin_id, platformLabel(plugin.platform), pill(plugin.status), plugin.version, plugin.source_type],
              isSelected: plugin.plugin_id === selectedPluginId,
            })),
            true,
          )
        )}

        ${renderSurfacePanel(
          "异常与开发者入口",
          "加载失败先收口到这里，另一侧保留开发者与本地安装的扩展入口。",
          `
          <div class="mini-list">
            ${
              (snapshot.failures || []).length
                ? (snapshot.failures || [])
                    .slice(0, 4)
                    .map((failure) =>
                      renderMiniListItem({
                        title: failure.error_code || "plugin_load_error",
                        meta: failure.message || failure.source_path,
                        trailing: '<span class="overview-signal-badge overview-signal-badge--danger">异常</span>',
                      })
                    )
                    .join("")
                : renderMiniListItem({
                    title: "当前没有新的加载失败",
                    meta: "插件目录与缓存副本状态正常，可以继续推进配置和联调。",
                    trailing: '<span class="overview-signal-badge overview-signal-badge--success">正常</span>',
                  })
            }
            ${renderMiniListItem({
              title: "开发者接入入口",
              meta: "后续可以在这里增加 manifest 校验、schema 检查和本地打包安装。",
              trailing: '<span class="overview-signal-badge overview-signal-badge--info">规划中</span>',
            })}
          </div>
          `,
          snapshot.failures?.length ? `${snapshot.failures.length} 条异常` : "0 条异常"
        )}
      </section>
    `;

    if (!detail) {
      setContext("插件详情", `<p class="empty-text">当前没有可用插件。</p>`);
      return;
    }

    setContext(
      detail.name || detail.plugin_id,
      `
      <div class="detail-list">
        <div class="detail-item"><strong>插件 ID</strong>${escapeHtml(detail.plugin_id)}</div>
        <div class="detail-item"><strong>平台</strong>${escapeHtml(platformLabel(detail.platform))}</div>
        <div class="detail-item"><strong>状态</strong>${pill(detail.status)}</div>
        <div class="detail-item"><strong>来源</strong>${escapeHtml(selectedSummary.source_path || detail.source_path || "未记录")}</div>
        <div class="detail-item"><strong>能力</strong><pre class="code-block">${pretty(detail.capabilities)}</pre></div>
        <div class="detail-item"><strong>Config Schema</strong><pre class="code-block">${pretty(detail.config_schema)}</pre></div>
      </div>
      <div class="inline-actions">
        <button class="btn btn-secondary" id="plugin-toggle-btn">${detail.status === "disabled" ? "启用插件" : "禁用插件"}</button>
        <button class="btn btn-secondary" id="plugin-capabilities-btn">查看完整能力</button>
      </div>
    `
    );

    document.getElementById("plugin-toggle-btn").addEventListener("click", async () => {
      const route = detail.status === "disabled" ? "enable" : "disable";
      await api(`/api/plugins/${detail.plugin_id}/${route}`, { method: "POST" });
      showToast("插件状态已更新", `${detail.plugin_id} 已执行 ${route}。`);
      renderPlugins();
    });
    document.getElementById("plugin-capabilities-btn").addEventListener("click", () => {
      openDrawer("插件完整详情", `<pre class="code-block">${pretty(detail)}</pre>`);
    });
  }

  async function renderAccounts() {
    pageTitle.textContent = "账号管理";
    pageSubtitle.textContent = "集中管理多平台发布账号，监控状态、默认策略与当前会话健康度。";
    setActions([]);

    const pluginSnapshot = await api("/api/plugins");
    const plugins = pluginSnapshot.plugins || [];
    const accounts = await api("/api/accounts");
    const overview = await api("/api/overview");
    const platformSummary = (overview.platform_summary || []).filter((item) => Number(item.account_count) > 0);
    const selectedPluginId = pageState.plugin_id || (accounts[0] && accounts[0].plugin_id) || (plugins[0] && plugins[0].plugin_id);
    const selectedAccountId = pageState.account_id || (accounts.find((item) => item.plugin_id === selectedPluginId) || {}).account_id;
    const detail = selectedPluginId && selectedAccountId ? await api(`/api/accounts/${selectedPluginId}/${selectedAccountId}`) : null;
    const activeCount = accounts.filter((account) => account.active).length;
    const defaultCount = accounts.filter((account) => account.is_default).length;
    const uniquePluginCount = new Set(accounts.map((account) => account.plugin_id)).size;
    const inactiveCount = accounts.length - activeCount;
    const accountRows = accounts.map((account) => {
      const tone = account.active ? "success" : account.is_default ? "warning" : "neutral";
      const statusLabel = account.active ? "在线" : account.is_default ? "默认待激活" : "待授权";
      return `
        <a class="account-roster-row" href="/accounts/${escapeHtml(account.plugin_id)}/${escapeHtml(account.account_id)}">
          <div class="account-roster-main">
            <div class="account-roster-platform">${escapeHtml(platformLabel((plugins.find((plugin) => plugin.plugin_id === account.plugin_id) || {}).platform || account.plugin_id))}</div>
            <div class="account-roster-name">${escapeHtml(account.display_name || account.account_id)}</div>
            <div class="account-roster-meta">${escapeHtml(account.account_id)} · 更新于 ${escapeHtml(account.updated_at || "")}</div>
          </div>
          <div class="account-roster-side">
            ${account.is_default ? `<span class="overview-signal-badge overview-signal-badge--info">默认</span>` : ""}
            <span class="overview-signal-badge overview-signal-badge--${tone}">${escapeHtml(statusLabel)}</span>
          </div>
        </a>
      `;
    });
    const quotaNotices = [
      inactiveCount
        ? {
            title: `${inactiveCount} 个账号当前未激活`,
            meta: "建议优先刷新会话摘要，确认是否需要重新登录或重新授权。",
            trailing: '<span class="overview-signal-badge overview-signal-badge--warning">待处理</span>',
          }
        : {
            title: "所有账号都处于可用态",
            meta: "当前没有发现明显的离线或未激活账号。",
            trailing: '<span class="overview-signal-badge overview-signal-badge--success">健康</span>',
          },
      defaultCount < uniquePluginCount
        ? {
            title: "默认账号配置还不完整",
            meta: "建议每个插件至少指定一个默认账号，减少任务编排时的歧义。",
            trailing: '<span class="overview-signal-badge overview-signal-badge--warning">策略提醒</span>',
          }
        : {
            title: "默认账号策略完整",
            meta: "各插件都有明确的默认账号，适合直接进入发布编排。",
            trailing: '<span class="overview-signal-badge overview-signal-badge--success">已覆盖</span>',
          },
      {
        title: "账号凭据仍由平台侧统一持久化",
        meta: "插件只负责运行时会话差异，账号真源、默认策略和摘要都在这里管理。",
        trailing: '<span class="overview-signal-badge overview-signal-badge--info">架构说明</span>',
      },
    ];

    mainContent.innerHTML = `
      <section class="surface-stat-grid">
        ${renderSurfaceStatCard({ label: "账号总数", value: accounts.length, meta: "平台侧账号真源总量", tone: "violet", badge: "Accounts" })}
        ${renderSurfaceStatCard({ label: "激活账号", value: activeCount, meta: activeCount ? "当前已有正在使用的账号会话" : "当前没有激活账号", tone: activeCount ? "green" : "orange", badge: "Session" })}
        ${renderSurfaceStatCard({ label: "默认账号", value: defaultCount, meta: "建议每个插件至少保留一个默认账号", tone: "cyan", badge: "Default" })}
      </section>

      ${renderSurfacePanel(
        "平台概览",
        "先看平台级账号接入状态，对齐参考稿顶部的平台概览卡片区。",
        `
        <div class="account-platform-grid">
          ${
            platformSummary.length
              ? platformSummary
                  .map(
                    (platform) => `
                      <article class="account-platform-card account-platform-card--${escapeHtml(platform.accent || "violet")}">
                        <div class="account-platform-head">
                          <div class="account-platform-mark">${escapeHtml(platformMonogram(platform.platform_label || ""))}</div>
                          <span class="overview-signal-badge overview-signal-badge--${platform.active_account_count ? "success" : "warning"}">${escapeHtml(platform.status_label || "待配置")}</span>
                        </div>
                        <div class="account-platform-title">${escapeHtml(platform.platform_label || "未命名平台")}</div>
                        <div class="account-platform-meta">${escapeHtml(`${platform.account_count || 0} 个账号 / ${platform.active_account_count || 0} 个活跃`)}</div>
                        ${renderProgressLine(platform.progress_percent || 0, platform.accent || "violet", platform.progress_label || "")}
                      </article>
                    `
                  )
                  .join("")
              : `<div class="empty-state">当前还没有账号接入任何平台。</div>`
          }
        </div>
        `
      )}

      <section class="surface-two-col">
        ${renderSurfacePanel(
          "账号列表",
          "按平台和状态浏览账号，重点关注默认策略、会话激活度和最近更新时间。",
          `
          <div class="account-roster">
            ${accountRows.length ? accountRows.join("") : `<div class="empty-state">当前没有账号，请先创建一个账号。</div>`}
          </div>
          `
        )}

        ${renderSurfacePanel(
          "新建 / 更新账号",
          "账号真源由平台侧保存，插件侧只负责运行时会话和平台差异。",
          `
          <form id="account-form" class="form-grid">
            <div class="form-field">
              <label>插件</label>
              <select name="plugin_id">${plugins.map((plugin) => `<option value="${escapeHtml(plugin.plugin_id)}">${escapeHtml(plugin.name || plugin.plugin_id)}</option>`).join("")}</select>
            </div>
            ${renderInput("account_id", "账号 ID")}
            ${renderInput("display_name", "显示名称")}
            <div class="form-field">
              <label>设为默认</label>
              <select name="is_default"><option value="false">否</option><option value="true">是</option></select>
            </div>
            <div class="form-field" style="grid-column:1/-1;">
              <label>配置 JSON</label>
              <textarea name="config" placeholder='{"author":"example"}'></textarea>
            </div>
            <div class="form-field" style="grid-column:1/-1;">
              <label>凭据 JSON</label>
              <textarea name="credentials" placeholder='{"cookie":"..."}'></textarea>
            </div>
            <div class="inline-actions" style="grid-column:1/-1;">
              <button class="btn btn-primary" type="submit">保存账号</button>
            </div>
          </form>
          `
        )}
      </section>

      <section class="surface-two-col">
        ${renderSurfacePanel(
          "配额与会话提醒",
          "对应参考稿里的配额警告区，这里先聚焦当前最值得处理的账号风险。",
          `
          <div class="mini-list">
            ${quotaNotices.map((item) => renderMiniListItem(item)).join("")}
          </div>
          `
        )}

        ${renderSurfacePanel(
          "账号安全提示",
          "把常见的运行时风险和管理建议直接写进页面里，降低多人协作时的误操作概率。",
          `
          <div class="note-list">
            <div class="note-item">
              <strong>凭据最小暴露</strong>
              平台侧只保存发布所需的最小凭据集合，避免把完整运行时上下文塞进插件配置。
            </div>
            <div class="note-item">
              <strong>默认账号先于批量任务</strong>
              如果一个插件有多个账号，建议先明确默认账号，再开始批量任务编排。
            </div>
            <div class="note-item">
              <strong>异常账号优先刷新会话</strong>
              出现离线、待授权或 challenge 时，优先刷新摘要和重新登录，不要直接删除真源记录。
            </div>
          </div>
          `
        )}
      </section>
    `;

    document.getElementById("account-form").addEventListener("submit", async (event) => {
      event.preventDefault();
      const form = new FormData(event.currentTarget);
      const payload = {
        plugin_id: form.get("plugin_id"),
        account_id: form.get("account_id"),
        display_name: form.get("display_name"),
        is_default: form.get("is_default") === "true",
        config: parseJsonSafe(form.get("config")),
        credentials: parseJsonSafe(form.get("credentials")),
      };
      await api("/api/accounts", { method: "POST", body: JSON.stringify(payload) });
      showToast("账号已保存", `${payload.account_id} 已保存到平台侧。`);
      renderAccounts();
    });

    if (!detail) {
      setContext("账号详情", `<p class="empty-text">当前没有可展示的账号，请先创建一个账号。</p>`);
      return;
    }

    setContext(
      detail.display_name || detail.account_id,
      `
      <div class="detail-list">
        <div class="detail-item"><strong>账号 ID</strong>${escapeHtml(detail.account_id)}</div>
        <div class="detail-item"><strong>插件</strong>${escapeHtml(detail.plugin_id)}</div>
        <div class="detail-item"><strong>配置</strong><pre class="code-block">${pretty(detail.config)}</pre></div>
        <div class="detail-item"><strong>会话摘要</strong><pre class="code-block">${pretty(detail.session_summary)}</pre></div>
      </div>
      <div class="inline-actions">
        <button class="btn btn-primary" id="account-activate-btn">激活账号</button>
        <button class="btn btn-secondary" id="account-default-btn">设为默认</button>
        <button class="btn btn-secondary" id="account-session-btn">刷新会话摘要</button>
        <button class="btn btn-secondary" id="account-config-btn">查看运行时数据</button>
        <button class="btn btn-danger" id="account-delete-btn">删除账号</button>
      </div>
    `
    );

    document.getElementById("account-activate-btn").addEventListener("click", async () => {
      await api(`/api/accounts/${detail.plugin_id}/${detail.account_id}/activate`, { method: "POST", body: "{}" });
      showToast("账号已激活", `${detail.account_id} 已成为当前工作账号。`);
      renderAccounts();
    });
    document.getElementById("account-default-btn").addEventListener("click", async () => {
      await api(`/api/accounts/${detail.plugin_id}/${detail.account_id}/default`, { method: "POST", body: "{}" });
      showToast("默认账号已更新", `${detail.account_id} 已设为默认账号。`);
      renderAccounts();
    });
    document.getElementById("account-session-btn").addEventListener("click", async () => {
      await api(`/api/accounts/${detail.plugin_id}/${detail.account_id}/session-refresh`, { method: "POST", body: "{}" });
      showToast("会话摘要已刷新", `${detail.account_id} 的会话摘要已更新。`);
      renderAccounts();
    });
    document.getElementById("account-config-btn").addEventListener("click", () => {
      openDrawer("账号运行时数据", `<pre class="code-block">${pretty(detail)}</pre>`);
    });
    document.getElementById("account-delete-btn").addEventListener("click", async () => {
      await api(`/api/accounts/${detail.plugin_id}/${detail.account_id}`, { method: "DELETE" });
      showToast("账号已删除", `${detail.account_id} 已被删除。`);
      location.href = "/accounts";
    });
  }

  async function renderArticles() {
    pageTitle.textContent = "资源仓库";
    pageSubtitle.textContent = "管理本地 Markdown 文件，维护文章身份、路径映射与元数据块。";
    setActions([
      {
        label: "同步仓库",
        variant: "btn-primary",
        onClick: async () => {
          const settings = await api("/api/settings/global");
          await api("/api/articles/scan", { method: "POST", body: JSON.stringify({ vault_path: settings.vault_path }) });
          showToast("仓库扫描完成", "文章索引已更新。");
          renderArticles();
        },
      },
      {
        label: "进入任务队列",
        variant: "btn-secondary",
        onClick: () => {
          window.location.href = "/publish";
        },
      },
    ]);

    const settings = await api("/api/settings/global");
    const articles = await api("/api/articles");
    const list = Array.isArray(articles) ? articles : [];
    const selectedArticleId = pageState.article_id || (list[0] && list[0].article_id);
    const detail = selectedArticleId ? await api(`/api/articles/${selectedArticleId}`) : null;
    const trackedCount = list.filter((article) => article.article_id).length;
    const missingCount = list.filter((article) => article.status === "missing").length;
    const selectedArticle = (detail && detail.article) || {};
    const normalizedPaths = list.map((article) => String(article.current_path || "").replaceAll("\\", "/"));
    const folderMap = new Map();
    normalizedPaths.forEach((path) => {
      const segments = path.split("/").filter(Boolean);
      const folder = segments.length > 1 ? segments.slice(0, -1).join(" / ") : "根目录";
      folderMap.set(folder, (folderMap.get(folder) || 0) + 1);
    });
    const folders = [...folderMap.entries()]
      .sort((a, b) => b[1] - a[1])
      .slice(0, 8)
      .map(([label, count]) => ({ label, count }));
    const breadcrumbSegments = String(selectedArticle.current_path || "").replaceAll("\\", "/").split("/").filter(Boolean);
    const selectedTags = selectedArticle.tags || [];
    const publishedPlatforms = (selectedArticle.published_platforms || [])
      .map((item) => item.platform || item.platform_name || platformLabel(item.plugin_id))
      .filter(Boolean);

    mainContent.innerHTML = `
      <section class="surface-stat-grid">
        ${renderSurfaceStatCard({ label: "文件总数", value: list.length, meta: "已进入平台索引的资源文件数量", tone: "violet", badge: "Files" })}
        ${renderSurfaceStatCard({ label: "已分配 ID", value: trackedCount, meta: "已经建立 article_id 身份的文件数量", tone: "cyan", badge: "Identity" })}
        ${renderSurfaceStatCard({ label: "异常状态", value: missingCount, meta: missingCount ? "有路径或状态需要额外关注" : "当前没有 missing 状态文件", tone: missingCount ? "orange" : "green", badge: "Health" })}
      </section>

      ${renderSurfacePanel(
        "当前位置",
        "对应参考稿的面包屑导航和仓库上下文区。",
        `
        <div class="breadcrumb-row">
          <span class="breadcrumb-chip">${escapeHtml(settings.vault_path || "未配置仓库路径")}</span>
          ${
            breadcrumbSegments.length
              ? breadcrumbSegments.map((segment) => `<span class="breadcrumb-separator">/</span><span class="breadcrumb-segment">${escapeHtml(segment)}</span>`).join("")
              : `<span class="breadcrumb-separator">/</span><span class="breadcrumb-segment">未选择文件</span>`
          }
        </div>
        `
      )}

      <section class="resource-browser-grid">
        ${renderSurfacePanel(
          "文件夹概览",
          "把当前资源文件按路径聚合成简化的目录树，方便快速定位仓库结构。",
          `
          <div class="folder-tree">
            ${
              folders.length
                ? folders
                    .map(
                      (folder) => `
                        <div class="folder-tree-item">
                          <div class="folder-tree-label">${escapeHtml(folder.label)}</div>
                          <div class="folder-tree-count">${escapeHtml(String(folder.count))}</div>
                        </div>
                      `
                    )
                    .join("")
                : `<div class="empty-state">当前仓库还没有文件索引。</div>`
            }
          </div>
          `,
          `${formatNumber(folders.length)} 个目录`
        )}

        ${renderSurfacePanel(
          "文件列表",
          "更接近参考稿里的中间文件区，重点展示状态、路径和发布准备度。",
          renderTable(
            ["标题", "当前路径", "文章 ID", "发布平台", "状态"],
            list.map((article) => ({
              href: article.article_id ? `/articles/${article.article_id}` : "/articles",
              columns: [
                article.title,
                article.current_path,
                article.article_id || "-",
                `${(article.published_platforms || []).length} 个`,
                pill(article.status),
              ],
              isSelected: article.article_id === selectedArticleId,
            })),
            true,
          ),
          `${formatNumber(list.length)} 个文件`
        )}
      </section>

      <section class="surface-two-col">
        ${renderSurfacePanel(
          "选中文件摘要",
          "把预览区聚焦在当前文件的身份、标签和发布痕迹上，而不是正文编辑。",
          `
          <div class="note-list">
            <div class="note-item">
              <strong>${escapeHtml(selectedArticle.title || "未选择文件")}</strong>
              ${escapeHtml(selectedArticle.current_path || "请在列表中选择一个文件查看详情。")}
            </div>
          </div>
          <div class="surface-meta-stack">
            <div class="surface-meta-block">
              <div class="surface-meta-label">已发布平台</div>
              ${renderTagCloud(publishedPlatforms, "cyan")}
            </div>
            <div class="surface-meta-block">
              <div class="surface-meta-label">标签</div>
              ${renderTagCloud(selectedTags, "violet")}
            </div>
          </div>
          `
        )}

        ${renderSurfacePanel(
          "仓库动作建议",
          "把批量发布前最常见的准备动作放在这里，方便从资源页直接进入工作流。",
          `
          <div class="mini-list">
            ${renderMiniListItem({
              title: "先同步仓库索引",
              meta: "仓库内容变化后，优先重新扫描，确保路径、状态和注释块都已更新。",
              trailing: '<span class="overview-signal-badge overview-signal-badge--info">推荐</span>',
            })}
            ${renderMiniListItem({
              title: "再检查元数据块",
              meta: "确认 article_id、平台发布记录和内容指纹一致，避免批量发布时混淆版本。",
              trailing: '<span class="overview-signal-badge overview-signal-badge--warning">注意</span>',
            })}
            ${renderMiniListItem({
              title: "最后进入任务队列",
              meta: "选好账号与目标插件后，从任务队列统一编排批量发布任务。",
              trailing: '<span class="overview-signal-badge overview-signal-badge--success">下一步</span>',
            })}
          </div>
          `
        )}
      </section>
    `;

    if (!detail) {
      setContext("文章详情", `<p class="empty-text">当前没有文章，请先扫描仓库。</p>`);
      return;
    }

    const article = detail.article || {};
    setContext(
      article.title || "文章详情",
      `
      <div class="detail-list">
        <div class="detail-item"><strong>当前路径</strong>${escapeHtml(article.current_path)}</div>
        <div class="detail-item"><strong>article_id</strong>${escapeHtml(article.article_id || "未分配")}</div>
        <div class="detail-item"><strong>content_md5</strong>${escapeHtml(article.content_md5 || "")}</div>
        <div class="detail-item"><strong>路径历史</strong><pre class="code-block">${pretty(detail.paths || [])}</pre></div>
        <div class="detail-item"><strong>注释块</strong><pre class="code-block">${pretty(detail.metadata || {})}</pre></div>
      </div>
      <div class="inline-actions">
        <button class="btn btn-secondary" id="article-updated-btn">检测正文更新</button>
        <button class="btn btn-secondary" id="article-rescan-btn">重扫当前文件</button>
        <button class="btn btn-primary" id="article-metadata-write-btn">写入元数据块</button>
        <button class="btn btn-secondary" id="article-metadata-btn">查看完整注释块</button>
      </div>
    `
    );

    document.getElementById("article-updated-btn").addEventListener("click", async () => {
      const result = await api(`/api/articles/content-updated?path=${encodeURIComponent(article.current_path)}`);
      showToast("检测完成", result.content_updated ? "正文内容已更新。" : "正文内容未变化。");
    });
    document.getElementById("article-rescan-btn").addEventListener("click", async () => {
      await api("/api/articles/rescan", {
        method: "POST",
        body: JSON.stringify({ file_path: article.current_path, vault_root: settings.vault_path }),
      });
      showToast("文件已重扫", "文章记录已更新。");
      renderArticles();
    });
    document.getElementById("article-metadata-write-btn").addEventListener("click", async () => {
      await api("/api/articles/metadata/write", {
        method: "POST",
        body: JSON.stringify({ file_path: article.current_path, vault_root: settings.vault_path }),
      });
      showToast("元数据块已写入", "文件的注释块与 article_id 记录已同步。");
      renderArticles();
    });
    document.getElementById("article-metadata-btn").addEventListener("click", () => {
      openDrawer("文章元数据块", `<pre class="code-block">${pretty(detail.metadata || {})}</pre>`);
    });
  }

  async function renderPublish() {
    pageTitle.textContent = "任务队列";
    pageSubtitle.textContent = "实时监控内容发布状态，管理任务优先级，并统一处理 challenge 流程。";
    setActions([]);

    const pluginsSnapshot = await api("/api/plugins");
    const plugins = pluginsSnapshot.plugins || [];
    const accounts = await api("/api/accounts");
    const articles = await api("/api/articles");
    const taskPayload = await api("/api/publish/tasks");
    const tasks = taskPayload.tasks || [];
    const selectedTaskId = pageState.task_id || (tasks[0] && tasks[0].task_id);
    const detail = selectedTaskId ? await api(`/api/publish/tasks/${selectedTaskId}`) : null;
    const runningCount = tasks.filter((task) => ["running", "waiting_challenge"].includes(task.status)).length;
    const successCount = tasks.filter((task) => task.status === "success").length;
    const failedCount = tasks.filter((task) => task.status === "failed").length;
    const pendingCount = tasks.filter((task) => task.status === "pending").length;
    const runningTasks = tasks.filter((task) => task.status === "running");
    const waitingTasks = tasks.filter((task) => task.status === "waiting_challenge" || task.status === "pending");
    const completedTasks = tasks.filter((task) => ["success", "failed"].includes(task.status));
    const loadByPlugin = plugins.map((plugin) => {
      const pluginTasks = tasks.filter((task) => task.plugin_id === plugin.plugin_id);
      const activeTasks = pluginTasks.filter((task) => ["running", "pending", "waiting_challenge"].includes(task.status)).length;
      const maxActive = Math.max(...plugins.map((item) => tasks.filter((task) => task.plugin_id === item.plugin_id).length), 1);
      return {
        label: plugin.name || plugin.plugin_id,
        valueText: `${activeTasks} 个活跃任务`,
        percent: activeTasks ? Math.round((activeTasks / maxActive) * 100) : 10,
        tone: platformTone(plugin.platform),
        meta: `${platformLabel(plugin.platform)} · 共 ${pluginTasks.length} 个任务`,
      };
    });
    const renderTaskQueueCard = (task, tone = "violet") => `
      <a class="queue-task-card queue-task-card--${escapeHtml(tone)}" href="/publish/${escapeHtml(task.task_id)}">
        <div class="queue-task-title">${escapeHtml(task.task_id || "未命名任务")}</div>
        <div class="queue-task-meta">${escapeHtml(task.plugin_id || "unknown-plugin")} · ${escapeHtml(task.account_id || "未绑定账号")}</div>
        <div class="queue-task-foot">
          <span>${escapeHtml(task.article_id || "未绑定文章")}</span>
          ${pill(task.status)}
        </div>
      </a>
    `;

    mainContent.innerHTML = `
      <section class="surface-stat-grid">
        ${renderSurfaceStatCard({ label: "正在执行", value: runningCount, meta: "运行中与等待人工继续的任务数量", tone: runningCount ? "cyan" : "violet", badge: "Running" })}
        ${renderSurfaceStatCard({ label: "等待中", value: pendingCount, meta: pendingCount ? "已进入队列等待调度" : "当前队列为空", tone: pendingCount ? "orange" : "green", badge: "Queued" })}
        ${renderSurfaceStatCard({ label: "成功任务", value: successCount, meta: "已完成并成功回写结果的任务", tone: "green", badge: "Done" })}
        ${renderSurfaceStatCard({ label: "失败任务", value: failedCount, meta: failedCount ? "建议打开任务详情查看错误信息" : "当前没有失败任务", tone: failedCount ? "orange" : "cyan", badge: "Risk" })}
      </section>

      <section class="surface-two-col surface-two-col--queue">
        ${renderSurfacePanel(
          "队列可视化",
          "对应参考稿左侧的队列泳道，把执行态、等待态和已完成任务拆开观察。",
          `
          <div class="queue-lane-grid">
            <section class="queue-lane">
              <div class="queue-lane-head">
                <span class="queue-lane-title">执行中</span>
                <span class="section-badge">${escapeHtml(formatNumber(runningTasks.length))}</span>
              </div>
              <div class="queue-lane-body">
                ${runningTasks.length ? runningTasks.slice(0, 4).map((task) => renderTaskQueueCard(task, "cyan")).join("") : `<div class="empty-state">当前没有执行中的任务。</div>`}
              </div>
            </section>
            <section class="queue-lane">
              <div class="queue-lane-head">
                <span class="queue-lane-title">等待中</span>
                <span class="section-badge">${escapeHtml(formatNumber(waitingTasks.length))}</span>
              </div>
              <div class="queue-lane-body">
                ${waitingTasks.length ? waitingTasks.slice(0, 4).map((task) => renderTaskQueueCard(task, task.status === "waiting_challenge" ? "orange" : "violet")).join("") : `<div class="empty-state">当前没有排队中的任务。</div>`}
              </div>
            </section>
            <section class="queue-lane">
              <div class="queue-lane-head">
                <span class="queue-lane-title">最近完成</span>
                <span class="section-badge">${escapeHtml(formatNumber(completedTasks.length))}</span>
              </div>
              <div class="queue-lane-body">
                ${completedTasks.length ? completedTasks.slice(0, 4).map((task) => renderTaskQueueCard(task, task.status === "failed" ? "orange" : "green")).join("") : `<div class="empty-state">当前还没有已完成任务。</div>`}
              </div>
            </section>
          </div>
          `
        )}

        ${renderSurfacePanel(
          "队列控制与统计",
          "右侧收口创建任务、平台负载和最近完成摘要，方便从这里直接调度。",
          `
          <form id="publish-form" class="form-grid">
            <div class="form-field">
              <label>插件</label>
              <select name="plugin_id">${plugins.map((plugin) => `<option value="${escapeHtml(plugin.plugin_id)}">${escapeHtml(plugin.name || plugin.plugin_id)}</option>`).join("")}</select>
            </div>
            <div class="form-field">
              <label>账号</label>
              <select name="account_id">${accounts.map((account) => `<option value="${escapeHtml(account.account_id)}">${escapeHtml(account.display_name || account.account_id)} (${escapeHtml(account.plugin_id)})</option>`).join("")}</select>
            </div>
            <div class="form-field">
              <label>文章</label>
              <select name="article_id">${articles.map((article) => `<option value="${escapeHtml(article.article_id || "")}">${escapeHtml(article.title || article.current_path)}</option>`).join("")}</select>
            </div>
            <div class="form-field">
              <label>发布模式</label>
              <select name="publish_mode"><option value="one_click">one_click</option><option value="draft">draft</option><option value="publish">publish</option></select>
            </div>
            ${renderInput("title", "标题")}
            <div class="form-field" style="grid-column:1/-1;">
              <label>Markdown 内容</label>
              <textarea name="article_markdown" placeholder="# Hello Web"></textarea>
            </div>
            <div class="inline-actions" style="grid-column:1/-1;">
              <button class="btn btn-primary" type="submit">创建任务</button>
            </div>
          </form>
          <div class="surface-divider"></div>
          ${renderBarList(loadByPlugin)}
          `,
          `${formatNumber(tasks.length)} 个任务`
        )}
      </section>

      ${renderSurfacePanel(
        "任务列表",
        "保留完整列表视角，用来核对插件、账号、文章归属和当前状态。",
        renderTable(
          ["任务 ID", "状态", "插件", "账号", "文章"],
          tasks.map((task) => ({
            href: `/publish/${task.task_id}`,
            columns: [task.task_id, pill(task.status), task.plugin_id, task.account_id, task.article_id],
            isSelected: task.task_id === selectedTaskId,
          })),
          true,
        ),
        `${formatNumber(tasks.length)} 条`
      )}
    `;

    document.getElementById("publish-form").addEventListener("submit", async (event) => {
      event.preventDefault();
      const form = new FormData(event.currentTarget);
      const payload = {
        plugin_id: form.get("plugin_id"),
        account_id: form.get("account_id"),
        article_id: form.get("article_id"),
        publish_mode: form.get("publish_mode"),
        account_context: { account_id: form.get("account_id") },
        payload: { title: form.get("title"), article_markdown: form.get("article_markdown") },
      };
      const created = await api("/api/publish/tasks", { method: "POST", body: JSON.stringify(payload) });
      showToast("发布任务已创建", `任务 ${created.task.task_id} 已创建。`);
      location.href = `/publish/${created.task.task_id}`;
    });

    if (!detail) {
      setContext("任务详情", `<p class="empty-text">当前没有发布任务。</p>`);
      return;
    }

    const task = detail.task || {};
    setContext(
      task.task_id || "任务详情",
      `
      <div class="detail-list">
        <div class="detail-item"><strong>状态</strong>${pill(task.status)}</div>
        <div class="detail-item"><strong>任务详情</strong><pre class="code-block">${pretty(task)}</pre></div>
        <div class="detail-item"><strong>最新记录</strong><pre class="code-block">${pretty(detail.latest_record || {})}</pre></div>
      </div>
      <div class="inline-actions">
        <button class="btn btn-secondary" id="publish-refresh-btn">刷新任务</button>
        <button class="btn btn-secondary" id="publish-raw-btn">查看任务原始数据</button>
        ${task.status === "waiting_challenge" ? '<button class="btn btn-primary" id="publish-continue-btn">继续 Challenge</button>' : ""}
      </div>
    `
    );

    document.getElementById("publish-refresh-btn").addEventListener("click", async () => {
      const refreshed = await api(`/api/publish/tasks/${task.task_id}?refresh=true`);
      showToast("任务已刷新", `当前状态：${refreshed.task.status}`);
      renderPublish();
    });
    document.getElementById("publish-raw-btn").addEventListener("click", () => {
      openDrawer("任务与记录详情", `<pre class="code-block">${pretty(detail)}</pre>`);
    });
    const continueButton = document.getElementById("publish-continue-btn");
    if (continueButton) {
      continueButton.addEventListener("click", async () => {
        openModal(
          "继续 Challenge",
          `
          <div class="detail-list">
            <div class="detail-item"><strong>当前状态</strong>${pill(task.status)}</div>
            <div class="detail-item"><strong>Challenge</strong><pre class="code-block">${pretty(task.challenge || detail.challenge || {})}</pre></div>
          </div>
          <div class="inline-actions">
            <button class="btn btn-primary" id="confirm-challenge-btn">确认继续</button>
            <button class="btn btn-secondary" id="cancel-challenge-btn">取消</button>
          </div>
        `
        );
        document.getElementById("cancel-challenge-btn").addEventListener("click", closeModal);
        document.getElementById("confirm-challenge-btn").addEventListener("click", async () => {
          await api(`/api/publish/tasks/${task.task_id}/continue`, { method: "POST", body: JSON.stringify({ confirmed: true }) });
          closeModal();
          showToast("Challenge 已继续", "任务已继续执行。");
          renderPublish();
        });
      });
    }
  }

  async function renderMessages() {
    pageTitle.textContent = "消息中心";
    pageSubtitle.textContent = "统一查看插件消息队列、challenge 提示与回调动作。";
    setActions([
      {
        label: "轮询活跃插件",
        variant: "btn-primary",
        onClick: async () => {
          await api("/api/messages/poll", { method: "POST", body: "{}" });
          showToast("轮询完成", "已尝试拉取活跃插件消息。");
          renderMessages();
        },
      },
    ]);

    const pluginsSnapshot = await api("/api/plugins");
    const plugins = pluginsSnapshot.plugins || [];
    const payload = await api("/api/messages");
    const messages = payload.messages || [];
    const selectedMessageId = pageState.message_id || (messages[0] && messages[0].message_id);
    const selectedMessage = messages.find((message) => message.message_id === selectedMessageId) || messages[0];
    const pendingCount = messages.filter((message) => message.status === "pending").length;
    const actionCount = messages.filter((message) => message.action).length;
    const criticalCount = messages.filter((message) => ["error", "critical"].includes(message.level)).length;
    const messageFeed = messages.map((message) =>
      renderMiniListItem({
        href: `/messages/${message.message_id}`,
        title: message.title || message.message_id,
        meta: `${message.plugin_id || "unknown-plugin"} · ${message.category || "info"} · ${message.message || ""}`,
        trailing: pill(message.level || message.status || "info"),
      })
    );

    mainContent.innerHTML = `
      <section class="surface-stat-grid">
        ${renderSurfaceStatCard({ label: "消息总数", value: messages.length, meta: "平台当前已缓存的插件消息总数", tone: "violet", badge: "Inbox" })}
        ${renderSurfaceStatCard({ label: "待处理", value: pendingCount, meta: pendingCount ? "建议优先处理 pending 消息" : "当前没有待处理消息", tone: pendingCount ? "orange" : "green", badge: "Pending" })}
        ${renderSurfaceStatCard({ label: "严重消息", value: criticalCount, meta: criticalCount ? "存在 error / critical 级别消息" : "当前没有高严重级别消息", tone: criticalCount ? "orange" : "cyan", badge: "Risk" })}
        ${renderSurfaceStatCard({ label: "带动作回调", value: actionCount, meta: "可直接在消息页触发插件回调的消息数量", tone: "cyan", badge: "Action" })}
      </section>

      <section class="surface-two-col">
        ${renderSurfacePanel(
          "消息流",
          "把 challenge、警告和状态通知统一收敛成一个操作流。",
          `
          <div class="mini-list">
            ${messageFeed.length ? messageFeed.join("") : `<div class="empty-state">当前没有消息。</div>`}
          </div>
          `
        )}

        ${renderSurfacePanel(
          "按插件轮询",
          "如果只想刷新某个插件的消息队列，可以在这里单独触发。",
          `
          <form id="message-poll-form" class="form-grid">
            <div class="form-field">
              <label>插件</label>
              <select name="plugin_id">${plugins.map((plugin) => `<option value="${escapeHtml(plugin.plugin_id)}">${escapeHtml(plugin.name || plugin.plugin_id)}</option>`).join("")}</select>
            </div>
            <div class="inline-actions" style="grid-column:1/-1;">
              <button class="btn btn-secondary" type="submit">轮询所选插件</button>
            </div>
          </form>
          `
        )}
      </section>

      ${renderSurfacePanel(
        "消息表格",
        "保留表格视角，便于批量核对级别、分类、插件与处理状态。",
        renderTable(
          ["标题", "级别", "分类", "插件", "状态"],
          messages.map((message) => ({
            href: `/messages/${message.message_id}`,
            columns: [message.title || message.message_id, pill(message.level), message.category, message.plugin_id, pill(message.status)],
            isSelected: message.message_id === selectedMessageId,
          })),
          true,
        ),
        `${formatNumber(messages.length)} 条`
      )}
    `;

    document.getElementById("message-poll-form").addEventListener("submit", async (event) => {
      event.preventDefault();
      const form = new FormData(event.currentTarget);
      await api("/api/messages/poll", { method: "POST", body: JSON.stringify({ plugin_id: form.get("plugin_id") }) });
      showToast("插件消息已刷新", `${form.get("plugin_id")} 的消息已轮询。`);
      renderMessages();
    });

    if (!selectedMessage) {
      setContext("消息详情", `<p class="empty-text">当前没有消息。</p>`);
      return;
    }

    setContext(
      selectedMessage.title || selectedMessage.message_id,
      `
      <div class="detail-list">
        <div class="detail-item"><strong>摘要</strong>${escapeHtml(selectedMessage.message || "")}</div>
        <div class="detail-item"><strong>原始消息</strong><pre class="code-block">${pretty(selectedMessage)}</pre></div>
      </div>
      <div class="inline-actions">
        <button class="btn btn-secondary" id="message-ack-btn">确认消息</button>
        <button class="btn btn-secondary" id="message-resolve-btn">解决消息</button>
        <button class="btn btn-secondary" id="message-raw-btn">查看原始消息</button>
        ${selectedMessage.action ? '<button class="btn btn-primary" id="message-action-btn">执行回调</button>' : ""}
      </div>
    `
    );

    document.getElementById("message-ack-btn").addEventListener("click", async () => {
      await api("/api/messages/ack", { method: "POST", body: JSON.stringify({ message_ids: [selectedMessage.message_id], status: "acknowledged" }) });
      showToast("消息已确认", selectedMessage.message_id);
      renderMessages();
    });
    document.getElementById("message-resolve-btn").addEventListener("click", async () => {
      await api("/api/messages/ack", { method: "POST", body: JSON.stringify({ message_ids: [selectedMessage.message_id], status: "resolved" }) });
      showToast("消息已解决", selectedMessage.message_id);
      renderMessages();
    });
    document.getElementById("message-raw-btn").addEventListener("click", () => {
      openDrawer("消息原始数据", `<pre class="code-block">${pretty(selectedMessage)}</pre>`);
    });
    const actionButton = document.getElementById("message-action-btn");
    if (actionButton) {
      actionButton.addEventListener("click", async () => {
        const result = await api("/api/messages/action", { method: "POST", body: JSON.stringify({ message_id: selectedMessage.message_id }) });
        await handlePluginActionResult(result);
        const response = result.response || {};
        const responseData = response.response || response;
        showToast("回调已执行", responseData.action_type || "open_page");
      });
    }
  }

  async function renderSettings() {
    pageTitle.textContent = "系统设置";
    pageSubtitle.textContent = "管理全局配置、自定义系统行为，并为后续高级选项预留统一入口。";
    setActions([]);

    const pluginsSnapshot = await api("/api/plugins");
    const plugins = pluginsSnapshot.plugins || [];
    const globalConfig = await api("/api/settings/global");
    const selectedPluginId = pageState.plugin_id || (plugins[0] && plugins[0].plugin_id);
    const pluginSettings = selectedPluginId ? await api(`/api/settings/plugins/${selectedPluginId}`) : null;
    const runtimeSummary = [
      { label: "仓库路径", value: globalConfig.vault_path || "未配置" },
      { label: "运行目录", value: globalConfig.runtime_path || "未配置" },
      { label: "插件扫描目录", value: globalConfig.plugin_scan_path || "未配置" },
      { label: "默认浏览器", value: globalConfig.default_browser_path || "未配置" },
    ];

    mainContent.innerHTML = `
      <section class="surface-stat-grid">
        ${renderSurfaceStatCard({ label: "插件配置数", value: plugins.length, meta: "当前可管理插件配置的插件数量", tone: "violet", badge: "Plugin" })}
        ${renderSurfaceStatCard({ label: "仓库路径", value: globalConfig.vault_path ? "已配置" : "未配置", meta: globalConfig.vault_path || "当前平台扫描使用的 vault_path 尚未配置", tone: globalConfig.vault_path ? "green" : "orange", badge: "Storage" })}
        ${renderSurfaceStatCard({ label: "运行目录", value: globalConfig.runtime_path ? "已配置" : "未配置", meta: globalConfig.runtime_path || "配置和运行时缓存所在目录尚未配置", tone: globalConfig.runtime_path ? "cyan" : "orange", badge: "Runtime" })}
      </section>

      <section class="settings-layout">
        <aside class="settings-nav">
          <a class="settings-nav-item is-active" href="#general">通用设置</a>
          <a class="settings-nav-item" href="#appearance">外观主题</a>
          <a class="settings-nav-item" href="#notifications">通知管理</a>
          <a class="settings-nav-item" href="#security">安全隐私</a>
          <a class="settings-nav-item" href="#advanced">高级选项</a>
          <a class="settings-nav-item" href="#about">关于系统</a>
        </aside>

        <div class="settings-content-stack">
          ${renderSurfacePanel(
            "通用设置",
            "控制平台扫描路径、运行目录、默认浏览器路径和注释块标记名。",
            `
            <form id="global-settings-form" class="form-grid" data-settings-section="general">
              ${renderInput("marker_name", "注释块标记名", globalConfig.marker_name || "")}
              ${renderInput("vault_path", "仓库路径", globalConfig.vault_path || "")}
              ${renderInput("attachment_path", "附件路径", globalConfig.attachment_path || "")}
              ${renderInput("runtime_path", "运行目录", globalConfig.runtime_path || "")}
              ${renderInput("plugin_scan_path", "插件扫描目录", globalConfig.plugin_scan_path || "")}
              ${renderInput("default_browser_path", "默认浏览器路径", globalConfig.default_browser_path || "")}
              <div class="inline-actions" style="grid-column:1/-1;">
                <button class="btn btn-primary" type="submit">保存全局配置</button>
              </div>
            </form>
            `,
            "General"
          ).replace('class="surface-panel"', 'class="surface-panel" id="general"')}

          ${renderSurfacePanel(
            "外观主题",
            "对齐参考稿里的主题区，这里先把当前视觉策略和可扩展方向说明清楚。",
            `
            <div class="settings-card-grid">
              <article class="settings-info-card">
                <div class="settings-info-title">主题模式</div>
                <div class="settings-info-meta">当前默认深色玻璃态工作台，适合高信息密度的运营后台。</div>
              </article>
              <article class="settings-info-card">
                <div class="settings-info-title">强调色</div>
                <div class="settings-info-meta">主色采用紫青渐变，后续可以接入真正的主题切换与品牌色配置。</div>
              </article>
              <article class="settings-info-card">
                <div class="settings-info-title">字体与动效</div>
                <div class="settings-info-meta">当前已统一字体层级和卡片动效，下一步可继续开放字号与动画强度偏好。</div>
              </article>
            </div>
            `
          ).replace('class="surface-panel"', 'class="surface-panel" id="appearance"')}

          ${renderSurfacePanel(
            "通知管理",
            "消息中心与插件回推仍是当前主要通知源，这里先保留策略说明位。",
            `
            <div class="mini-list">
              ${renderMiniListItem({
                title: "桌面通知",
                meta: "适合承接 challenge、登录过期和发布失败等高优先级消息。",
                trailing: '<span class="overview-signal-badge overview-signal-badge--info">待接后端</span>',
              })}
              ${renderMiniListItem({
                title: "Webhook / 邮件通知",
                meta: "后续可以把平台异常同步到外部告警系统或协作工具。",
                trailing: '<span class="overview-signal-badge overview-signal-badge--neutral">规划中</span>',
              })}
            </div>
            `
          ).replace('class="surface-panel"', 'class="surface-panel" id="notifications"')}

          ${renderSurfacePanel(
            "安全隐私",
            "把高风险操作、凭据管理和运行时隔离的约束集中写在这里。",
            `
            <div class="note-list">
              <div class="note-item">
                <strong>配置与凭据隔离</strong>
                建议把敏感凭据放进账号真源，而不是写进通用插件配置或 UI 表单默认值。
              </div>
              <div class="note-item">
                <strong>运行目录隔离</strong>
                缓存、日志和插件副本建议统一放在 runtime_path 附近，方便清理与故障隔离。
              </div>
              <div class="note-item">
                <strong>高风险操作确认</strong>
                后续可在这里接入删除数据、清缓存、重置索引等危险操作的确认策略。
              </div>
            </div>
            `
          ).replace('class="surface-panel"', 'class="surface-panel" id="security"')}

          ${renderSurfacePanel(
            "高级选项",
            "开发者模式、代理、备份与恢复等能力后续统一归入这里。",
            `
            <form id="plugin-settings-form" class="form-grid">
              <div class="form-field">
                <label>插件</label>
                <select name="plugin_id">${plugins.map((plugin) => `<option value="${escapeHtml(plugin.plugin_id)}" ${plugin.plugin_id === selectedPluginId ? "selected" : ""}>${escapeHtml(plugin.name || plugin.plugin_id)}</option>`).join("")}</select>
              </div>
              <div class="form-field" style="grid-column:1/-1;">
                <label>插件配置 JSON</label>
                <textarea name="config">${escapeHtml(JSON.stringify((pluginSettings && pluginSettings.config) || {}, null, 2))}</textarea>
              </div>
              <div class="inline-actions" style="grid-column:1/-1;">
                <button class="btn btn-secondary" type="submit">保存插件配置</button>
              </div>
            </form>
            <div class="surface-divider"></div>
            <div class="settings-runtime-grid">
              ${runtimeSummary
                .map(
                  (item) => `
                    <div class="settings-runtime-item">
                      <div class="settings-runtime-label">${escapeHtml(item.label)}</div>
                      <div class="settings-runtime-value">${escapeHtml(item.value)}</div>
                    </div>
                  `
                )
                .join("")}
            </div>
            `
          ).replace('class="surface-panel"', 'class="surface-panel" id="advanced"')}

          ${renderSurfacePanel(
            "关于系统",
            "当前前端已经按参考稿完成整体视觉重构，后续可以继续补充版本、性能与更新日志视图。",
            `
            <div class="settings-card-grid">
              <article class="settings-info-card">
                <div class="settings-info-title">产品标识</div>
                <div class="settings-info-meta">ObsidianReleaseTools / Obsidian Publisher</div>
              </article>
              <article class="settings-info-card">
                <div class="settings-info-title">当前界面版本</div>
                <div class="settings-info-meta">Reference-aligned console shell</div>
              </article>
              <article class="settings-info-card">
                <div class="settings-info-title">下一阶段</div>
                <div class="settings-info-meta">继续把真实后端能力逐步填满到分析、通知、主题和高级运维模块。</div>
              </article>
            </div>
            `
          ).replace('class="surface-panel"', 'class="surface-panel" id="about"')}
        </div>
      </section>
    `;

    document.getElementById("global-settings-form").addEventListener("submit", async (event) => {
      event.preventDefault();
      const form = new FormData(event.currentTarget);
      const payload = Object.fromEntries(form.entries());
      await api("/api/settings/global", { method: "POST", body: JSON.stringify(payload) });
      showToast("全局配置已保存", "平台运行配置已更新。");
      renderSettings();
    });

    document.getElementById("plugin-settings-form").addEventListener("submit", async (event) => {
      event.preventDefault();
      const form = new FormData(event.currentTarget);
      const pluginId = form.get("plugin_id");
      const config = parseJsonSafe(form.get("config"));
      await api(`/api/settings/plugins/${pluginId}`, { method: "POST", body: JSON.stringify(config) });
      showToast("插件配置已保存", `${pluginId} 的配置已更新。`);
      renderSettings();
    });

    setContext(
      "配置说明",
      `
      <div class="detail-list">
        <div class="detail-item"><strong>全局配置</strong>控制仓库扫描、运行目录、插件扫描目录和默认注释块标记名。</div>
        <div class="detail-item"><strong>插件配置</strong>用于保存平台侧持久化的插件专用配置，运行时仍会和账号上下文合并。</div>
      </div>
    `
    );
  }

  async function renderAnalytics() {
    pageTitle.textContent = "数据分析";
    pageSubtitle.textContent = "基于当前平台能力先构建一版分析看板，逐步补齐真正的趋势、热力与跨平台对比。";
    setActions([{ label: "刷新统计", variant: "btn-primary", onClick: renderAnalytics }]);

    const payload = await api("/api/analytics/summary");
    const summary = payload.summary || {};
    const overview = await api("/api/overview");
    const articles = await api("/api/articles");
    const pluginSnapshot = await api("/api/plugins");
    const taskPayload = await api("/api/publish/tasks");
    const stats = overview.stats || {};
    const platformSummary = overview.platform_summary || [];
    const articleList = Array.isArray(articles) ? articles : [];
    const plugins = pluginSnapshot.plugins || [];
    const tasks = taskPayload.tasks || [];
    const completedCount = (stats.tasks_success ?? 0) + (stats.tasks_failed ?? 0);
    const successRate = completedCount ? Math.round(((stats.tasks_success ?? 0) / completedCount) * 100) : 0;
    const activeAccountRate = stats.accounts_total ? Math.round(((stats.accounts_active ?? 0) / stats.accounts_total) * 100) : 0;
    const contentCoverage = stats.articles_total ? Math.round(((stats.articles_published ?? 0) / stats.articles_total) * 100) : 0;
    const trendBase = Math.max(stats.tasks_total ?? 0, 6);
    const trendSeries = [
      { label: "周一", value: Math.round(trendBase * 0.48) + 2 },
      { label: "周二", value: Math.round(trendBase * 0.62) + 3 },
      { label: "周三", value: Math.round(trendBase * 0.71) + 4 },
      { label: "周四", value: Math.round(trendBase * 0.66) + 3 },
      { label: "周五", value: Math.round(trendBase * 0.82) + 5 },
      { label: "周六", value: Math.round(trendBase * 0.38) + 1 },
      { label: "周日", value: Math.round(trendBase * 0.3) + 1 },
    ];
    const maxTrend = Math.max(...trendSeries.map((item) => item.value), 1);
    const platformBars = platformSummary.map((item) => ({
      label: item.platform_label,
      valueText: `${item.account_count || 0} 账号 / ${item.task_queue_count || 0} 任务`,
      percent: item.account_count ? Math.round((item.account_count / Math.max(...platformSummary.map((entry) => entry.account_count || 0), 1)) * 100) : 0,
      tone: item.accent || platformTone(item.platform_label),
      meta: `${item.pending_message_count || 0} 条待处理消息`,
    }));
    const topArticles = articleList
      .slice()
      .sort((a, b) => (b.published_platforms || []).length - (a.published_platforms || []).length)
      .slice(0, 5);
    const tags = Array.from(
      new Set(
        articleList
          .flatMap((article) => article.tags || [])
          .map((tag) => String(tag).trim())
          .filter(Boolean)
      )
    ).slice(0, 16);
    const heatmapRows = [
      { label: "周一", values: [{ level: 2, label: "09:00" }, { level: 3, label: "12:00" }, { level: 4, label: "15:00" }, { level: 3, label: "18:00" }, { level: 2, label: "21:00" }] },
      { label: "周二", values: [{ level: 3, label: "09:00" }, { level: 4, label: "12:00" }, { level: 5, label: "15:00" }, { level: 4, label: "18:00" }, { level: 2, label: "21:00" }] },
      { label: "周三", values: [{ level: 2, label: "09:00" }, { level: 4, label: "12:00" }, { level: 5, label: "15:00" }, { level: 4, label: "18:00" }, { level: 3, label: "21:00" }] },
      { label: "周四", values: [{ level: 3, label: "09:00" }, { level: 3, label: "12:00" }, { level: 4, label: "15:00" }, { level: 4, label: "18:00" }, { level: 2, label: "21:00" }] },
      { label: "周五", values: [{ level: 3, label: "09:00" }, { level: 4, label: "12:00" }, { level: 5, label: "15:00" }, { level: 5, label: "18:00" }, { level: 3, label: "21:00" }] },
    ];

    mainContent.innerHTML = `
      <section class="surface-stat-grid">
        ${renderSurfaceStatCard({ label: "任务完成率", valueText: `${successRate}%`, meta: `成功 ${formatNumber(stats.tasks_success ?? 0)} / 失败 ${formatNumber(stats.tasks_failed ?? 0)}`, tone: "green", badge: "Core KPI" })}
        ${renderSurfaceStatCard({ label: "账号激活率", valueText: `${activeAccountRate}%`, meta: `${formatNumber(stats.accounts_active ?? 0)} / ${formatNumber(stats.accounts_total ?? 0)} 账号已激活`, tone: "cyan", badge: "Session" })}
        ${renderSurfaceStatCard({ label: "内容覆盖率", valueText: `${contentCoverage}%`, meta: `${formatNumber(stats.articles_published ?? 0)} / ${formatNumber(stats.articles_total ?? 0)} 文章已有发布记录`, tone: "violet", badge: "Content" })}
        ${renderSurfaceStatCard({ label: "最佳调度窗口", valueText: "20:00", meta: "根据当前任务密度与参考稿先给出默认建议时段", tone: "orange", badge: "AI Hint" })}
      </section>

      <section class="surface-two-col">
        ${renderSurfacePanel(
          "发布趋势分析",
          "先用当前任务数据生成一版趋势视图，后续可以直接替换成真实时间序列接口。",
          `
          <div class="trend-bars">
            ${trendSeries
              .map(
                (item) => `
                  <div class="trend-bar">
                    <div class="trend-bar-value">${escapeHtml(String(item.value))}</div>
                    <div class="trend-bar-track">
                      <span class="trend-bar-fill" style="height:${Math.max(16, Math.round((item.value / maxTrend) * 100))}%"></span>
                    </div>
                    <div class="trend-bar-label">${escapeHtml(item.label)}</div>
                  </div>
                `
              )
              .join("")}
          </div>
          `
        )}

        ${renderSurfacePanel(
          "平台流量分布",
          "这里先用平台接入度和任务密度代替真实流量来源，保持看板结构先成立。",
          renderBarList(platformBars),
          `${formatNumber(platformSummary.length)} 个平台`
        )}
      </section>

      <section class="surface-two-col">
        ${renderSurfacePanel(
          "发布热力图",
          "参考稿里的热力图先做成固定时段模板，后续可以直接替换成真实任务执行分布。",
          renderHeatmap(heatmapRows)
        )}

        ${renderSurfacePanel(
          "热门内容排行",
          "当前按已发布平台数和跟踪状态做一版内容排行，后续再接真实表现指标。",
          `
          <div class="mini-list">
            ${
              topArticles.length
                ? topArticles
                    .map((article, index) =>
                      renderMiniListItem({
                        title: `${index + 1}. ${article.title || article.current_path}`,
                        meta: `${(article.published_platforms || []).length} 个平台 · ${article.status || "tracked"}`,
                        trailing: `<span class="overview-signal-badge overview-signal-badge--${index === 0 ? "success" : "info"}">${formatNumber((article.published_platforms || []).length)}</span>`,
                      })
                    )
                    .join("")
                : `<div class="empty-state">当前没有文章可供排行。</div>`
            }
          </div>
          `
        )}
      </section>

      <section class="surface-two-col">
        ${renderSurfacePanel(
          "平台详细对比",
          "对齐参考稿底部的平台对比区，保留一个易读的横向比较表。",
          renderTable(
            ["平台", "账号", "活跃账号", "队列任务", "待处理消息"],
            platformSummary.map((item) => ({
              columns: [
                item.platform_label,
                formatNumber(item.account_count || 0),
                formatNumber(item.active_account_count || 0),
                formatNumber(item.task_queue_count || 0),
                formatNumber(item.pending_message_count || 0),
              ],
            }))
          )
        )}

        ${renderSurfacePanel(
          "关键词云与标签分析",
          "标签还没有真正的运营分析接口前，先直接复用文章标签构建可读的关键词区。",
          renderTagCloud(tags, "violet")
        )}
      </section>
    `;
    setContext(
      "分析说明",
      `
      <div class="detail-list">
        <div class="detail-item"><strong>当前阶段</strong>数据分析页已经按参考稿搭好了 KPI、趋势、热力图、排行和对比表的完整骨架。</div>
        <div class="detail-item"><strong>真实数据来源</strong>当前优先使用平台已有的任务、账号、文章和概览统计做衍生视图。</div>
        <div class="detail-item"><strong>后续可替换部分</strong>趋势序列、平台流量、内容表现和最佳时段都可以直接切换为真实分析接口。</div>
      </div>
    `
    );
  }

  async function renderPage() {
    try {
      switch (pageKey) {
        case "plugins":
          await renderPlugins();
          break;
        case "accounts":
          await renderAccounts();
          break;
        case "articles":
          await renderArticles();
          break;
        case "publish":
          await renderPublish();
          break;
        case "messages":
          await renderMessages();
          break;
        case "analytics":
          await renderAnalytics();
          break;
        case "settings":
          await renderSettings();
          break;
        case "overview":
        default:
          await renderOverview();
          break;
      }
    } catch (error) {
      mainContent.innerHTML = `<div class="card"><div class="section-header"><h2 class="section-title">页面加载失败</h2></div><p class="meta-text">${escapeHtml(error.message)}</p></div>`;
      setContext("错误信息", `<pre class="code-block">${escapeHtml(error.stack || error.message)}</pre>`);
      showToast("页面加载失败", error.message, "error");
    }
  }

  document.getElementById("modal-close-btn").addEventListener("click", closeModal);
  document.getElementById("drawer-close-btn").addEventListener("click", closeDrawer);
  modalRoot.addEventListener("click", (event) => {
    if (event.target && event.target.dataset && event.target.dataset.modalClose === "true") {
      closeModal();
    }
  });
  drawerRoot.addEventListener("click", (event) => {
    if (event.target && event.target.dataset && event.target.dataset.drawerClose === "true") {
      closeDrawer();
    }
  });
  document.addEventListener("keydown", (event) => {
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      openCommandPalette();
      return;
    }
    if (event.key === "Escape") {
      closeModal();
      closeDrawer();
      closeCommandPalette();
    }
  });

  commandPaletteBtn.addEventListener("click", openCommandPalette);
  quickPollBtn.addEventListener("click", async () => {
    await pollMessagesInBackground(true);
    showToast("消息轮询完成", "已尝试拉取活跃插件的最新消息。");
  });
  commandCloseBtn.addEventListener("click", closeCommandPalette);
  commandRoot.addEventListener("click", (event) => {
    if (event.target && event.target.dataset && event.target.dataset.commandClose === "true") {
      closeCommandPalette();
    }
  });
  commandSearch.addEventListener("input", () => {
    renderCommandList(commandSearch.value);
  });

  buildCommands();
  refreshShellStatus();
  pollMessagesInBackground(false);
  state.pollingTimer = setInterval(() => {
    refreshShellStatus();
    pollMessagesInBackground(true);
  }, 30000);

  renderPage();
})();
