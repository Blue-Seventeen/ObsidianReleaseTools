def normalize_text(value: str) -> str:
    """把可能包含 Unicode 转义的字符串规范化成可读文本。"""
    if "\\u" in value or "\\U" in value:
        try:
            return value.encode("utf-8").decode("unicode_escape")
        except Exception:
            return value
    return value
