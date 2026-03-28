from src.main.parser.metadata import MetadataBlock, PublishedPlatformRecord
from src.main.parser.service import MetadataBlockService


def test_parse_and_render_metadata_block_round_trip() -> None:
    service = MetadataBlockService()
    markdown = """%%Hack3rxReleaseTools
{
  "marker_version": 1,
  "article_id": "art-123",
  "content_md5": "hash-001",
  "published_platforms": [
    {
      "plugin_id": "plugin-mp.weixin.qq.com",
      "account_id": "wechat-main",
      "platform_article_id": "123456",
      "status": "published"
    }
  ]
}
%%

# Demo
正文内容 #tag-one
"""

    parsed = service.parse_markdown(markdown)

    assert parsed.metadata is not None
    assert parsed.metadata.article_id == "art-123"
    assert parsed.metadata.marker_name == "Hack3rxReleaseTools"
    assert parsed.tags == ("tag-one",)
    assert parsed.title == "Demo"
    assert service.render_metadata_block(parsed.metadata) in markdown


def test_content_md5_ignores_metadata_block_changes() -> None:
    service = MetadataBlockService()
    body = "# Demo\n正文内容\n"

    first = service.upsert_metadata_block(
        body,
        MetadataBlock(
            article_id="art-aaa",
            content_md5="md5-a",
        ),
    )
    second = service.upsert_metadata_block(
        body,
        MetadataBlock(
            article_id="art-bbb",
            content_md5="md5-b",
            published_platforms=[
                PublishedPlatformRecord(
                    plugin_id="plugin-mp.weixin.qq.com",
                    account_id="wechat-main",
                    platform_article_id="98765",
                    status="published",
                )
            ],
        ),
    )

    assert service.strip_metadata_block(first) == body
    assert service.strip_metadata_block(second) == body
    assert service.compute_content_md5(first) == service.compute_content_md5(second)
