# WS03 文章身份

## 目标

实现元数据块解析、文章身份跟踪、内容指纹计算与库扫描能力。

## 归属写入集合

- `src/main/parser/`
- `src/main/articles/`
- 元数据块解析与身份跟踪相关测试

## 禁止改动

- `src/main/config/`
- `src/main/accounts/`
- `src/main/publish/`
- `src/main/web/`

## 主要任务

1. 解析 Obsidian 特殊注释块。
2. 计算 `content_md5` 时剔除该注释块。
3. 在首次受管发布时生成稳定的 `article_id`。
4. 以以下信息构建文章身份：
   - `article_id`
   - `content_md5`
   - 当前路径
5. 跟踪路径移动并重连历史记录。
6. 扫描库内 Markdown 文件并写入文章记录。

## 建议文件

- `src/main/parser/service.py`
- `src/main/parser/markdown.py`
- `src/main/parser/metadata_block.py`
- `src/main/parser/metadata.py`
- `src/main/parser/attachments.py`
- `src/main/parser/fingerprint.py`
- `src/main/articles/service.py`
- `src/main/articles/scanner.py`
- `src/main/articles/watcher.py`
- `src/main/articles/identity.py`
- `src/main/articles/repository.py`
- `src/main/articles/models.py`

## 验收标准

- 含元数据块的文件可被正确解析。
- 仅元数据块变化时，`content_md5` 保持稳定。
- 文件移动后仍可解析为同一 `article_id`。
- 正文变化会更新 `content_md5`，但不改变 `article_id`。

## 验证

- 元数据块解析与回写单元测试
- 去块后 md5 计算单元测试
- 路径移动场景集成测试

## 交接

对外暴露清晰的服务 API：

- 扫描库
- 按 `article_id` 获取文章
- 将元数据块回写到文件
- 检测内容是否更新
