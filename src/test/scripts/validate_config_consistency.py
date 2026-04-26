"""配置文件一致性验证脚本"""

import sys
import json
from pathlib import Path
from typing import Dict, List, Any


class ConfigValidator:
    """配置文件一致性验证器"""

    def __init__(self, project_root: Path = None):
        if project_root is None:
            # 使用绝对路径解析项目根目录
            current_file = Path(__file__).resolve()
            self.project_root = current_file.parents[3]  # src/test/scripts → src/test → src → 项目根
        else:
            self.project_root = Path(project_root).resolve()

        self.config_dir = self.project_root / "res" / "config"
        self.template_dir = self.project_root / "res" / "template_config"

    def validate_all(self) -> Dict[str, List[str]]:
        """验证所有配置文件"""
        results = {
            "config_files": [],
            "template_files": [],
            "consistency_issues": [],
            "missing_files": [],
            "schema_issues": []
        }

        # 验证配置文件
        for config_file in self.config_dir.glob("*.json"):
            issues = self._validate_json_file(config_file)
            if issues:
                results["config_files"].append({
                    "file": str(config_file),
                    "issues": issues
                })

        # 验证模板文件
        for template_file in self.template_dir.glob("*.template.json"):
            issues = self._validate_template_file(template_file)
            if issues:
                results["template_files"].append({
                    "file": str(template_file),
                    "issues": issues
                })

        # 验证一致性
        consistency_issues = self._validate_config_template_consistency()
        results["consistency_issues"].extend(consistency_issues)

        # 检查缺失文件
        missing_files = self._check_required_files()
        results["missing_files"].extend(missing_files)

        # 验证 schema
        schema_issues = self._validate_schema_versions()
        results["schema_issues"].extend(schema_issues)

        return results

    def _validate_json_file(self, file_path: Path) -> List[str]:
        """验证 JSON 文件格式和内容"""
        issues = []

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            return [f"JSON 解析错误: {e}"]
        except Exception as e:
            return [f"文件读取错误: {e}"]

        # 检查必需字段
        required_fields = ['schema_version']
        for field in required_fields:
            if field not in data:
                issues.append(f"缺少必需字段: {field}")

        # 检查 schema_version 类型
        if 'schema_version' in data and not isinstance(data['schema_version'], int):
            issues.append("schema_version 必须是整数")

        return issues

    def _validate_template_file(self, file_path: Path) -> List[str]:
        """验证模板文件格式和内容"""
        issues = []

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            return [f"JSON 解析错误: {e}"]
        except Exception as e:
            return [f"文件读取错误: {e}"]

        # 支持旧声明式模板（fields）和新嵌套模板（__own_* 元数据）。
        if 'fields' in data:
            required_fields = ['template_version', 'target_file', 'description', 'fields']
            for field in required_fields:
                if field not in data:
                    issues.append(f"缺少必需字段: {field}")
            if not isinstance(data['fields'], list):
                issues.append("fields 必须是数组")
            else:
                for i, field in enumerate(data['fields']):
                    field_issues = self._validate_template_field(field, i)
                    issues.extend(field_issues)
        else:
            if 'schema_version' not in data:
                issues.append("嵌套模板缺少必需字段: schema_version")
            has_own_metadata = any(str(key).startswith("__own_") for key in data)
            if not has_own_metadata:
                issues.append("嵌套模板缺少 __own_* 文档元数据")

        return issues

    def _validate_template_field(self, field: Dict[str, Any], index: int) -> List[str]:
        """验证模板字段"""
        issues = []
        prefix = f"fields[{index}]"

        required_fields = ['path', 'type', 'required', 'default', 'description']
        for field_name in required_fields:
            if field_name not in field:
                issues.append(f"{prefix}: 缺少必需字段 {field_name}")

        if 'type' in field:
            valid_types = ['string', 'integer', 'number', 'boolean', 'array', 'object', 'any']
            if field['type'] not in valid_types:
                issues.append(f"{prefix}: 无效的类型 {field['type']}，必须是 {valid_types}")

        if 'required' in field and not isinstance(field['required'], bool):
            issues.append(f"{prefix}: required 必须是布尔值")

        return issues

    def _validate_config_template_consistency(self) -> List[str]:
        """验证配置文件与模板文件的一致性"""
        issues = []

        config_files = {f.stem: f for f in self.config_dir.glob("*.json")}
        template_files = {f.stem.replace('.template', ''): f for f in self.template_dir.glob("*.template.json")}

        # 检查每个配置文件是否有对应的模板文件
        for config_name, config_file in config_files.items():
            if config_name not in template_files:
                issues.append(f"配置文件 {config_name}.json 缺少对应的模板文件")

        # 检查每个模板文件是否有对应的配置文件
        for template_name, template_file in template_files.items():
            if template_name not in config_files:
                issues.append(f"模板文件 {template_name}.template.json 缺少对应的配置文件")

        return issues

    def _check_required_files(self) -> List[str]:
        """检查必需的配置文件是否存在"""
        issues = []
        required_files = [
            'app.json',
            'ui.json',
            'platforms.json',
            'analytics.json',
            'plugins.json',
            'policies.json',
            'resource_repository.json',
            'settings.json',
            'quota.json'
        ]

        for filename in required_files:
            file_path = self.config_dir / filename
            if not file_path.exists():
                issues.append(f"缺少必需配置文件: {filename} (路径: {file_path})")

        return issues

    def _validate_schema_versions(self) -> List[str]:
        """验证 schema 版本一致性"""
        issues = []

        # 检查所有配置文件的 schema_version
        schema_versions = {}
        for config_file in self.config_dir.glob("*.json"):
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if 'schema_version' in data:
                        schema_versions[config_file.name] = data['schema_version']
            except Exception as e:
                issues.append(f"无法读取 {config_file.name}: {e}")

        # 检查 schema_version 是否一致
        if schema_versions:
            version_values = set(schema_versions.values())
            if len(version_values) > 1:
                issues.append(f"schema_version 不一致: {schema_versions}")

        return issues

    def generate_report(self) -> str:
        """生成验证报告"""
        results = self.validate_all()
        report = []

        report.append("=" * 60)
        report.append("配置文件一致性验证报告")
        report.append("=" * 60)
        report.append("")

        # 概要
        total_issues = (
            len(results["config_files"]) +
            len(results["template_files"]) +
            len(results["consistency_issues"]) +
            len(results["missing_files"]) +
            len(results["schema_issues"])
        )

        if total_issues == 0:
            report.append("✅ 所有检查通过，配置文件一致性良好")
            report.append("")
        else:
            report.append(f"❌ 发现 {total_issues} 个问题")
            report.append("")

        # 配置文件问题
        if results["config_files"]:
            report.append("配置文件问题:")
            for file_result in results["config_files"]:
                report.append(f"  - {file_result['file']}")
                for issue in file_result['issues']:
                    report.append(f"    • {issue}")
            report.append("")

        # 模板文件问题
        if results["template_files"]:
            report.append("模板文件问题:")
            for file_result in results["template_files"]:
                report.append(f"  - {file_result['file']}")
                for issue in file_result['issues']:
                    report.append(f"    • {issue}")
            report.append("")

        # 一致性问题
        if results["consistency_issues"]:
            report.append("一致性问题:")
            for issue in results["consistency_issues"]:
                report.append(f"  • {issue}")
            report.append("")

        # 缺失文件
        if results["missing_files"]:
            report.append("缺失文件:")
            for issue in results["missing_files"]:
                report.append(f"  • {issue}")
            report.append("")

        # Schema 问题
        if results["schema_issues"]:
            report.append("Schema 问题:")
            for issue in results["schema_issues"]:
                report.append(f"  • {issue}")
            report.append("")

        report.append("=" * 60)

        return "\n".join(report)


def main():
    """主函数"""
    import sys
    import io

    # 设置标准输出为 UTF-8 编码
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    validator = ConfigValidator()
    report = validator.generate_report()
    print(report)

    # 退出码
    results = validator.validate_all()
    total_issues = (
        len(results["config_files"]) +
        len(results["template_files"]) +
        len(results["consistency_issues"]) +
        len(results["missing_files"]) +
        len(results["schema_issues"])
    )

    return 0 if total_issues == 0 else 1


if __name__ == "__main__":
    exit(main())
