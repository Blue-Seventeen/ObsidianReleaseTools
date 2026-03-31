# 共享壳与页面适配器 - Smoke 测试

## 测试命令

### 1. 启动应用

```bash
# 确保在项目根目录
cd G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools

# 启动 Flask 应用
python -m src.main
```

### 2. 访问各页面

在浏览器中访问以下 URL，检查是否正常加载：

- http://localhost:5000/ - 全局概览
- http://localhost:5000/plugins - 插件中心
- http://localhost:5000/accounts - 账号管理
- http://localhost:5000/articles - 资源仓库
- http://localhost:5000/publish - 任务队列
- http://localhost:5000/messages - 消息中心
- http://localhost:5000/analytics - 数据分析
- http://localhost:5000/settings - 系统设置

### 3. 检查控制台

在浏览器开发者工具中检查：

1. **控制台无错误**
2. **确认以下日志出现**：
   - `[SharedUtils] 共享工具库已加载`
   - `[PageAdapter] 页面适配器已加载`
   - `[ShellUI] Shell 交互逻辑已加载`
   - `[AppHelpers] 应用辅助模块已加载`
   - `[PageRenderers] 页面渲染器已加载`
   - `[App] 应用已初始化`

### 4. 测试功能

- [ ] 点击导航切换页面
- [ ] 按 Ctrl+K 打开命令面板
- [ ] 点击命令执行（如"刷新插件"）
- [ ] 点击"刷新消息"按钮
- [ ] 检查 Shell 状态数字是否更新
- [ ] 测试错误场景（关闭后端，查看错误状态）

### 5. 测试 API 兼容性

```bash
# 测试直接返回 pageData 的形态
curl http://localhost:5000/api/overview

# 测试包装返回的形态（需要后端支持）
curl http://localhost:5000/api/analytics/dashboard
```
