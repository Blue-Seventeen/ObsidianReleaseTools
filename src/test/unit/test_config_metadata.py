"""Unit tests for configuration metadata module."""

import pytest

from src.main.config.metadata import (
    FieldMetadata,
    SectionMetadata,
    build_field_index,
    build_ui_schema,
    get_field_metadata,
    get_navigation_config,
    get_section_metadata,
    list_field_metadata,
    list_section_metadata,
    validate_field_value,
)


class TestFieldMetadata:
    """Tests for FieldMetadata."""

    def test_get_field_metadata_returns_correct_metadata(self) -> None:
        meta = get_field_metadata("general.language")
        assert meta is not None
        assert meta.path == "general.language"
        assert meta.type == "string"
        assert meta.required is True
        assert meta.default == "zh-CN"
        assert meta.readonly is False

    def test_get_field_metadata_for_unknown_field(self) -> None:
        meta = get_field_metadata("unknown.field")
        assert meta is None

    def test_list_field_metadata_filters_by_section(self) -> None:
        general_fields = list_field_metadata("general")
        assert len(general_fields) > 0
        assert all("general" in f.path for f in general_fields)

        appearance_fields = list_field_metadata("appearance")
        assert len(appearance_fields) > 0
        assert all("appearance" in f.path for f in appearance_fields)

    def test_list_field_metadata_returns_all_when_no_section(self) -> None:
        all_fields = list_field_metadata()
        assert len(all_fields) > 30  # Should have many fields

    def test_validate_field_value_accepts_valid_value(self) -> None:
        is_valid, error = validate_field_value("general.language", "en-US")
        assert is_valid is True
        assert error is None

    def test_validate_field_value_rejects_invalid_type(self) -> None:
        is_valid, error = validate_field_value("general.language", 123)
        assert is_valid is False
        assert "must be a string" in error

    def test_validate_field_value_rejects_disallowed_value(self) -> None:
        is_valid, error = validate_field_value("general.language", "de-DE")
        assert is_valid is False
        assert "must be one of" in error

    def test_validate_field_value_checks_range(self) -> None:
        is_valid, error = validate_field_value("appearance.interface_scale_percent", 200)
        assert is_valid is False
        assert "must be <=" in error

    def test_validate_field_value_checks_pattern(self) -> None:
        is_valid, error = validate_field_value("appearance.accent_color", "not-a-color")
        assert is_valid is False
        assert "pattern" in error.lower()

    def test_validate_field_value_skips_unknown_fields(self) -> None:
        is_valid, error = validate_field_value("unknown.field", "anything")
        assert is_valid is True
        assert error is None


class TestSectionMetadata:
    """Tests for SectionMetadata."""

    def test_get_section_metadata(self) -> None:
        meta = get_section_metadata("general")
        assert meta is not None
        assert meta.id == "general"
        assert meta.title == "通用设置"
        assert meta.icon == "settings"
        assert meta.icon_tone == "purple"

    def test_get_section_metadata_for_unknown_section(self) -> None:
        meta = get_section_metadata("unknown")
        assert meta is None

    def test_list_section_metadata_is_sorted(self) -> None:
        sections = list_section_metadata()
        assert len(sections) > 0

        # Check that sections are sorted by order
        orders = [s.order for s in sections]
        assert orders == sorted(orders)


class TestNavigationConfig:
    """Tests for navigation configuration."""

    def test_get_navigation_config(self) -> None:
        nav = get_navigation_config()
        assert len(nav) > 0

        # Check structure
        for item in nav:
            assert "id" in item
            assert "label" in item
            assert "icon" in item


class TestUISchema:
    """Tests for UI schema building."""

    def test_build_ui_schema_includes_navigation(self) -> None:
        schema = build_ui_schema()
        assert "navigation" in schema
        assert len(schema["navigation"]) > 0

    def test_build_ui_schema_includes_sections(self) -> None:
        schema = build_ui_schema()
        assert "sections" in schema
        assert len(schema["sections"]) > 0

        # Check section structure
        section = schema["sections"][0]
        assert "id" in section
        assert "title" in section
        assert "icon" in section
        assert "fields" in section

    def test_build_ui_schema_includes_field_constraints(self) -> None:
        schema = build_ui_schema()

        # Find a field with constraints
        for section in schema["sections"]:
            for field in section["fields"]:
                if field.get("minValue") is not None:
                    return  # Found a field with constraints

        pytest.fail("No field with constraints found in schema")

    def test_build_ui_schema_includes_special_field_lists(self) -> None:
        schema = build_ui_schema()
        assert "readonlyFields" in schema
        assert "initOnlyFields" in schema
        assert "sensitiveFields" in schema


class TestFieldIndex:
    """Tests for field index building."""

    def test_build_field_index_returns_dict(self) -> None:
        index = build_field_index()
        assert isinstance(index, dict)

    def test_build_field_index_includes_known_fields(self) -> None:
        index = build_field_index()
        assert "general.language" in index
        assert "appearance.theme_mode" in index

    def test_build_field_index_includes_all_metadata(self) -> None:
        index = build_field_index()
        field_meta = index["general.language"]

        assert "type" in field_meta
        assert "required" in field_meta
        assert "default" in field_meta
        assert "description" in field_meta
        assert "readonly" in field_meta
