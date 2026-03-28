from src.main.articles.service import ArticleService


def test_scan_vault_reconnects_article_after_path_move(tmp_path) -> None:
    service = ArticleService()
    original_file = tmp_path / "notes" / "demo.md"
    original_file.parent.mkdir(parents=True, exist_ok=True)
    original_file.write_text("# Demo\n正文\n", encoding="utf-8")

    metadata = service.write_metadata_block_back_to_file(original_file, vault_root=tmp_path)
    article_id = metadata.article_id

    moved_file = tmp_path / "archive" / "renamed.md"
    moved_file.parent.mkdir(parents=True, exist_ok=True)
    original_file.replace(moved_file)

    service.scan_vault(tmp_path)
    article = service.get_article_by_id(article_id)

    assert article is not None
    assert article.current_path == "archive/renamed.md"
    assert article.article_id == article_id

    path_records = {item.path: item for item in service.list_article_paths(article_id)}
    assert path_records["notes/demo.md"].is_deleted is True
    assert path_records["notes/demo.md"].is_current is False
    assert path_records["archive/renamed.md"].is_current is True
    assert path_records["archive/renamed.md"].is_deleted is False
