# 共享壳与页面适配器 - 迁移补充件

## 迁移步骤

### 阶段 1: 保持兼容

1. 保留原有 `console.html` 和 `app.js`
2. 新增共享壳和适配器系统
3. 逐步将页面迁移到新系统

### 阶段 2: 逐页迁移

对于每个页面：

1. **创建工作区模板**
   ```bash
   cp src/main/web/templates/console.html \
      src/main/web/templates/workspace/{page_key}.html
   ```

2. **提取渲染函数**
   - 将原 `app.js` 中的 `render{PageKey}()` 函数移至 `pages/renderers.js`
   - 更新函数使用 `PageAdapter.getPageContent()` 和 `SharedUtils`

3. **注册页面适配器**
   - 在 `app.js` 中调用 `PageAdapter.registerPage()`

4. **更新路由**
   - 修改 `routes/console.py` 使用 `_render_workspace()`

### 阶段 3: 清理旧代码

1. 移除 `console.html`
2. 移除 `app.js` 中的旧渲染逻辑
3. 确保所有页面使用适配器模式

## 迁移检查清单

- [ ] 创建工作区模板
- [ ] 提取渲染函数到 renderers.js
- [ ] 使用 PageAdapter 注册页面
- [ ] 更新路由使用 workspace 模板
- [ ] 测试页面加载和刷新
- [ ] 测试错误处理
- [ ] 测试命令面板
- [ ] 测试 Shell 状态更新

## 回滚计划

如果迁移出现问题：

1. 恢复 `console.html` 作为默认模板
2. 在 `routes/console.py` 使用 `_render_console()` 替代 `_render_workspace()`
3. 恢复原始 `app.js`
