# 前端诊断脚本 (Windows PowerShell)
# 用于验证前端加载链路是否正常

param(
    [string]$BaseUrl = "http://localhost:5000"
)

$ErrorActionPreference = "Stop"

$Total = 0
$Failed = 0

# 颜色函数
function Write-Success {
    param([string]$Message)
    Write-Host "  ✅ $Message" -ForegroundColor Green
}

function Write-Failure {
    param([string]$Message)
    Write-Host "  ❌ $Message" -ForegroundColor Red
}

function Write-Section {
    param([string]$Message)
    Write-Host "`n$Message" -ForegroundColor Yellow
}

function Write-Header {
    param([string]$Message)
    Write-Host "$Message" -ForegroundColor Cyan
}

# 辅助函数
function Test-Url {
    param(
        [string]$Url,
        [string]$Description
    )

    $script:Total++
    try {
        $response = Invoke-WebRequest -Uri "$BaseUrl$Url" -UseBasicParsing -Method Head -TimeoutSec 5
        if ($response.StatusCode -eq 200) {
            Write-Success "$Description - $($response.StatusCode)"
            return $true
        } else {
            Write-Failure "$Description - $($response.StatusCode)"
            $script:Failed++
            return $false
        }
    } catch {
        $statusCode = $_.Exception.Response.StatusCode.value__
        Write-Failure "$Description - $statusCode"
        $script:Failed++
        return $false
    }
}

function Test-Api {
    param(
        [string]$Url,
        [string]$Description
    )

    $script:Total++
    try {
        $response = Invoke-WebRequest -Uri "$BaseUrl$Url" -UseBasicParsing -Method Get -TimeoutSec 5
        if ($response.StatusCode -eq 200) {
            Write-Success "$Description - $($response.StatusCode)"
            return $true
        } else {
            Write-Failure "$Description - $($response.StatusCode)"
            $script:Failed++
            return $false
        }
    } catch {
        $statusCode = $_.Exception.Response.StatusCode.value__
        Write-Failure "$Description - $statusCode"
        $script:Failed++
        return $false
    }
}

# 主程序
Write-Header "=== 前端诊断 ==="
Write-Host "目标: $BaseUrl"

# 1. 验证页面路由
Write-Section "1. 验证页面路由："

$routes = @(
    @{ Url = "/overview"; Desc = "概览页" },
    @{ Url = "/plugins"; Desc = "插件页" },
    @{ Url = "/accounts"; Desc = "账号页" },
    @{ Url = "/articles"; Desc = "文章页" },
    @{ Url = "/analytics"; Desc = "分析页" },
    @{ Url = "/publish"; Desc = "发布页" },
    @{ Url = "/messages"; Desc = "消息页" },
    @{ Url = "/quotas"; Desc = "配额页" },
    @{ Url = "/settings"; Desc = "设置页" }
)

foreach ($route in $routes) {
    Test-Url -Url $route.Url -Description $route.Desc
}

# 2. 验证 API 端点
Write-Section "2. 验证 API 端点："

$endpoints = @(
    @{ Url = "/health"; Desc = "健康检查" },
    @{ Url = "/api/shell/status"; Desc = "Shell 状态" },
    @{ Url = "/api/plugins"; Desc = "插件列表" },
    @{ Url = "/api/settings/global"; Desc = "全局设置" },
    @{ Url = "/api/overview"; Desc = "概览数据" }
)

foreach ($endpoint in $endpoints) {
    Test-Api -Url $endpoint.Url -Description $endpoint.Desc
}

# 3. 验证共享脚本
Write-Section "3. 验证共享脚本加载："

$sharedScripts = @(
    @{ Url = "/static/shared/utils.js"; Desc = "工具函数" },
    @{ Url = "/static/shared/page-adapter.js"; Desc = "页面适配器" },
    @{ Url = "/static/shared/shell-ui.js"; Desc = "Shell UI" },
    @{ Url = "/static/shared/app-helpers.js"; Desc = "应用辅助函数" },
    @{ Url = "/static/pages/renderers.js"; Desc = "页面渲染器" }
)

foreach ($script in $sharedScripts) {
    Test-Url -Url $script.Url -Description $script.Desc
}

# 4. 验证主入口脚本
Write-Section "4. 验证主入口脚本："
Test-Url -Url "/static/app.js" -Description "应用主入口"

# 5. 验证 Shell 状态 API 内容
Write-Section "5. 验证 Shell 状态 API 内容："

try {
    $shellStatus = Invoke-RestMethod -Uri "$BaseUrl/api/shell/status" -Method Get -TimeoutSec 5
    $runningCount = if ($shellStatus.running_count) { $shellStatus.running_count } else { 0 }
    $messageCount = if ($shellStatus.message_count) { $shellStatus.message_count } else { 0 }
    Write-Success "Shell 状态 - running: $runningCount, messages: $messageCount"
} catch {
    Write-Failure "Shell 状态 - 响应格式错误"
    $script:Failed++
}

# 总结
Write-Header "`n=== 诊断总结 ==="
Write-Host "总计: $Total 项"
Write-Host "通过: $($Total - $Failed) 项"
Write-Host "失败: $Failed 项"

if ($Failed -eq 0) {
    Write-Host "`n✅ 所有检查通过！" -ForegroundColor Green
    exit 0
} else {
    Write-Host "`n❌ 有 $Failed 项检查失败，请排查问题" -ForegroundColor Red
    exit 1
}
