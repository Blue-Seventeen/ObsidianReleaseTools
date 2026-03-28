export function createQrDisplay({ statusNode, statusTextNode, qrImageNode, pageImageNode }) {
  return {
    renderState(state) {
      statusNode.textContent = state.status || "UNKNOWN";
      statusTextNode.textContent = state.status_text || "";
      const stamp = `t=${Date.now()}`;
      if (state.qr_src || state.status === "SCANNED" || state.status === "WAIT_SCAN" || state.status === "EXPIRED") {
        qrImageNode.src = `/api/login/qr-image?${stamp}`;
      }
      if (state.status !== "NOT_STARTED") {
        pageImageNode.src = `/api/login/page-image?${stamp}`;
      }
    },

    reset() {
      statusNode.textContent = "NOT_STARTED";
      statusTextNode.textContent = "登录会话尚未启动";
      qrImageNode.removeAttribute("src");
      pageImageNode.removeAttribute("src");
    },
  };
}
