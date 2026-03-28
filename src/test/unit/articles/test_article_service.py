from src.main.articles.service import ArticleService


def test_changed_body_updates_md5_without_changing_article_id(tmp_path) -> None:
    service = ArticleService()
    article_file = tmp_path / "demo.md"
    article_file.write_text("# Demo\n第一版正文\n", encoding="utf-8")

    metadata = service.write_metadata_block_back_to_file(article_file, vault_root=tmp_path)
    initial_md5 = metadata.content_md5
    article_id = metadata.article_id

    updated_markdown = article_file.read_text(encoding="utf-8").replace("第一版正文", "第二版正文")
    article_file.write_text(updated_markdown, encoding="utf-8")

    assert service.detect_content_updated(article_file) is True

    service.scan_vault(tmp_path)
    article = service.get_article_by_id(article_id)

    assert article is not None
    assert article.article_id == article_id
    assert article.content_md5 != initial_md5
    assert article.content_updated is True
    assert article.status == "content_updated"
