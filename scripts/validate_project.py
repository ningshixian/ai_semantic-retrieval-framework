#!/usr/bin/env python3
"""
项目完整性验证脚本
"""
import os
import sys
import json
from pathlib import Path
from typing import List, Dict, Any


class ProjectValidator:
    def __init__(self, root_dir: str):
        self.root_dir = Path(root_dir)
        self.errors = []
        self.warnings = []

    def validate_structure(self):
        """验证项目结构"""
        required_dirs = [
            "core",
            "core/interfaces",
            "core/services",
            "core/models",
            "core/exceptions",
            "plugins",
            "plugins/retrievers",
            "plugins/rankers",
            "plugins/extractors",
            "api",
            "api/routers",
            "api/schemas",
            "api/dependencies",
            "config",
            "utils",
            "examples",
            "tests",
            "data",
            "scripts"
        ]

        required_files = [
            "main.py",
            "README.md",
            "LICENSE",
            "requirements.txt",
            "requirements-dev.txt",
            "run.sh",
            "Dockerfile",
            "docker-compose.yml",
            ".env.example",
            "config/settings.py",
            "core/__init__.py",
            "core/interfaces/__init__.py",
            "core/services/__init__.py",
            "api/__init__.py",
            "api/routers/__init__.py",
            "api/schemas/__init__.py",
            "data/sample_knowledge.json",
            "plugins/retrievers/mock_retriever.py",
            "plugins/rankers/mock_ranker.py",
            "plugins/extractors/mock_extractor.py",
            "api/routers/search.py",
            "api/routers/nlp.py",
            "api/dependencies.py",
            "api/schemas/request.py",
            "api/schemas/response.py",
            "tests/test_basic.py",
            "examples/basic_usage.py",
            "scripts/security_check.py"
        ]

        print("📁 验证项目结构...")

        # 检查目录
        for dir_path in required_dirs:
            full_path = self.root_dir / dir_path
            if not full_path.exists():
                self.errors.append(f"缺失目录: {dir_path}")
            elif not full_path.is_dir():
                self.errors.append(f"不是目录: {dir_path}")

        # 检查文件
        for file_path in required_files:
            full_path = self.root_dir / file_path
            if not full_path.exists():
                self.errors.append(f"缺失文件: {file_path}")
            elif not full_path.is_file():
                self.errors.append(f"不是文件: {file_path}")

        return len(self.errors) == 0

    def validate_python_imports(self):
        """验证Python导入"""
        print("🐍 验证Python导入...")

        # 检查关键模块能否导入
        modules_to_check = [
            "main",
            "config.settings",
            "core.interfaces",
            "core.services",
            "api.routers.search",
            "api.routers.nlp",
            "plugins.retrievers.mock_retriever",
            "plugins.rankers.mock_ranker",
            "plugins.extractors.mock_extractor"
        ]

        for module_name in modules_to_check:
            try:
                __import__(module_name)
                print(f"  ✓ {module_name}")
            except ImportError as e:
                self.errors.append(f"导入失败 {module_name}: {e}")
            except Exception as e:
                self.warnings.append(f"导入警告 {module_name}: {e}")

        return len(self.errors) == 0

    def validate_config_files(self):
        """验证配置文件"""
        print("⚙️  验证配置文件...")

        # 检查 .env.example
        env_example = self.root_dir / ".env.example"
        if env_example.exists():
            content = env_example.read_text()
            required_vars = ["ENV", "HOST", "PORT", "DEBUG"]
            for var in required_vars:
                if f"{var}=" not in content:
                    self.warnings.append(f".env.example 缺少变量: {var}")

        # 检查 settings.py
        settings_file = self.root_dir / "config" / "settings.py"
        if settings_file.exists():
            content = settings_file.read_text()
            if "BaseSettings" not in content:
                self.warnings.append("settings.py 可能未使用 Pydantic BaseSettings")

        return True

    def validate_sample_data(self):
        """验证示例数据"""
        print("📊 验证示例数据...")

        sample_file = self.root_dir / "data" / "sample_knowledge.json"
        if sample_file.exists():
            try:
                with open(sample_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                if not isinstance(data, list):
                    self.errors.append("sample_knowledge.json 应该是列表")
                elif len(data) < 5:
                    self.warnings.append("示例数据较少，建议添加更多")

                # 检查数据结构
                for i, item in enumerate(data[:3]):  # 只检查前3个
                    if not isinstance(item, dict):
                        self.errors.append(f"示例数据第 {i+1} 项不是字典")
                    elif "content" not in item:
                        self.errors.append(f"示例数据第 {i+1} 项缺少 content 字段")

            except json.JSONDecodeError as e:
                self.errors.append(f"sample_knowledge.json JSON解析错误: {e}")
            except Exception as e:
                self.warnings.append(f"示例数据检查警告: {e}")

        return len(self.errors) == 0

    def validate_dependencies(self):
        """验证依赖文件"""
        print("📦 验证依赖文件...")

        req_files = ["requirements.txt", "requirements-dev.txt", "requirements-full.txt"]
        for req_file in req_files:
            file_path = self.root_dir / req_file
            if file_path.exists():
                content = file_path.read_text()
                lines = [line.strip() for line in content.split('\n') if line.strip()]

                if not lines:
                    self.warnings.append(f"{req_file} 为空")

                # 检查核心依赖
                if req_file == "requirements.txt":
                    core_deps = ["fastapi", "uvicorn", "pydantic"]
                    for dep in core_deps:
                        if not any(dep in line for line in lines):
                            self.warnings.append(f"{req_file} 缺少核心依赖: {dep}")

        return True

    def validate_documentation(self):
        """验证文档"""
        print("📚 验证文档...")

        # 检查 README
        readme_file = self.root_dir / "README.md"
        if readme_file.exists():
            content = readme_file.read_text()
            required_sections = [
                "特性", "快速开始", "使用示例",
                "架构设计", "配置", "贡献指南"
            ]

            for section in required_sections:
                if f"# {section}" not in content and f"## {section}" not in content:
                    self.warnings.append(f"README.md 缺少章节: {section}")

        # 检查许可证
        license_file = self.root_dir / "LICENSE"
        if not license_file.exists():
            self.errors.append("缺少 LICENSE 文件")

        return len(self.errors) == 0

    def run_all_checks(self) -> bool:
        """运行所有检查"""
        print("🔍 开始项目完整性验证...")
        print("=" * 50)

        checks = [
            ("项目结构", self.validate_structure),
            ("Python导入", self.validate_python_imports),
            ("配置文件", self.validate_config_files),
            ("示例数据", self.validate_sample_data),
            ("依赖文件", self.validate_dependencies),
            ("文档", self.validate_documentation),
        ]

        all_passed = True
        for check_name, check_func in checks:
            print(f"\n{check_name}:")
            try:
                if check_func():
                    print(f"  ✅ 通过")
                else:
                    print(f"  ❌ 失败")
                    all_passed = False
            except Exception as e:
                print(f"  ❌ 检查异常: {e}")
                all_passed = False

        print("\n" + "=" * 50)
        print("📋 验证结果:")

        if self.errors:
            print("\n❌ 错误:")
            for error in self.errors:
                print(f"  • {error}")
            all_passed = False

        if self.warnings:
            print("\n⚠️  警告:")
            for warning in self.warnings:
                print(f"  • {warning}")

        if all_passed and not self.warnings:
            print("\n🎉 所有检查通过！项目完整。")
        elif all_passed:
            print("\n✅ 基本检查通过，但有警告需要关注。")
        else:
            print("\n❌ 项目完整性检查失败。")

        return all_passed

    def generate_report(self) -> Dict[str, Any]:
        """生成验证报告"""
        return {
            "errors": self.errors,
            "warnings": self.warnings,
            "total_errors": len(self.errors),
            "total_warnings": len(self.warnings),
            "passed": len(self.errors) == 0
        }


def main():
    """主函数"""
    validator = ProjectValidator(".")
    success = validator.run_all_checks()

    # 生成报告文件
    report = validator.generate_report()
    report_file = Path("project_validation_report.json")
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"\n📄 详细报告已保存到: {report_file}")

    if not success:
        sys.exit(1)


if __name__ == "__main__":
    main()