#!/bin/bash
# 前端诊断脚本
# 用于验证前端加载链路是否正常

set -e

BASE_URL="${BASE_URL:-http://localhost:5000}"
FAILED=0
TOTAL=0

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

echo -e "${CYAN}=== 前端诊断 ===${NC}"
echo -e "目标: ${BASE_URL}"
echo ""

# 辅助函数
check_url() {
  local url="$1"
  local description="$2"

  TOTAL=$((TOTAL + 1))
  status=$(curl -s -o /dev/null -w "%{http_code}" "${BASE_URL}${url}" --max-time 5 2>/dev/null || echo "000")

  if [ "$status" = "200" ]; then
    echo -e "  ${GREEN}✅${NC} ${description} - ${status}"
    return 0
  else
    echo -e "  ${RED}❌${NC} ${description} - ${status}"
    FAILED=$((FAILED + 1))
    return 1
  fi
}

# 1. 验证页面路由
echo -e "${YELLOW}1. 验证页面路由：${NC}"
routes=(
  "/overview:概览页"
  "/plugins:插件页"
  "/accounts:账号页"
  "/articles:文章页"
  "/analytics:分析页"
  "/publish:发布页"
  "/messages:消息页"
  "/quotas:配额页"
  "/settings:设置页"
)

for route_info in "${routes[@]}"; do
  route="${route_info%%:*}"
  desc="${route_info##*:}"
  check_url "$route" "$desc"
done

# 2. 验证 API 端点
echo ""
echo -e "${YELLOW}2. 验证 API 端点：${NC}"
endpoints=(
  "/health:健康检查"
  "/api/shell/status:Shell 状态"
  "/api/plugins:插件列表"
  "/api/settings/global:全局设置"
  "/api/overview:概览数据"
)

for endpoint_info in "${endpoints[@]}"; do
  endpoint="${endpoint_info%%:*}"
  desc="${endpoint_info##*:}"
  check_url "$endpoint" "$desc"
done

# 3. 验证共享脚本
echo ""
echo -e "${YELLOW}3. 验证共享脚本加载：${NC}"
shared_scripts=(
  "/static/shared/utils.js:工具函数"
  "/static/shared/page-adapter.js:页面适配器"
  "/static/shared/shell-ui.js:Shell UI"
  "/static/shared/app-helpers.js:应用辅助函数"
  "/static/pages/renderers.js:页面渲染器"
)

for script_info in "${shared_scripts[@]}"; do
  script="${script_info%%:*}"
  desc="${script_info##*:}"
  check_url "$script" "$desc"
done

# 4. 验证主入口脚本
echo ""
echo -e "${YELLOW}4. 验证主入口脚本：${NC}"
check_url "/static/app.js" "应用主入口"

# 5. 验证 Shell 状态 API 内容
echo ""
echo -e "${YELLOW}5. 验证 Shell 状态 API 内容：${NC}"
shell_status=$(curl -s "${BASE_URL}/api/shell/status" 2>/dev/null || echo "{}")
if echo "$shell_status" | jq -e '.running_count' >/dev/null 2>&1; then
  running_count=$(echo "$shell_status" | jq -r '.running_count // 0')
  message_count=$(echo "$shell_status" | jq -r '.message_count // 0')
  echo -e "  ${GREEN}✅${NC} Shell 状态 - running: ${running_count}, messages: ${message_count}"
else
  echo -e "  ${RED}❌${NC} Shell 状态 - 响应格式错误"
  FAILED=$((FAILED + 1))
fi

# 总结
echo ""
echo -e "${CYAN}=== 诊断总结 ===${NC}"
echo -e "总计: ${TOTAL} 项"
echo -e "通过: $((TOTAL - FAILED)) 项"
echo -e "失败: ${FAILED} 项"

if [ $FAILED -eq 0 ]; then
  echo -e "\n${GREEN}✅ 所有检查通过！${NC}"
  exit 0
else
  echo -e "\n${RED}❌ 有 ${FAILED} 项检查失败，请排查问题${NC}"
  exit 1
fi
