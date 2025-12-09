#!/usr/bin/env python3
"""
安全扫描脚本
检查代码中的敏感信息
"""
import os
import re
import json
from pathlib import Path
from typing import List, Dict, Any, Set
import argparse


class SecurityScanner:
    def __init__(self, root_dir: str):
        self.root_dir = Path(root_dir)
        self.sensitive_patterns = {
            "hardcoded_passwords": [
                r'password\s*=\s*["\'][^"\']+["\']',
                r'passwd\s*=\s*["\'][^"\']+["\']',
                r'pwd\s*=\s*["\'][^"\']+["\']',
                r'secret\s*=\s*["\'][^"\']+["\']',
                r'token\s*=\s*["\'][^"\']+["\']',
                r'key\s*=\s*["\'][^"\']+["\']',
                r'api[_-]?key\s*=\s*["\'][^"\']+["\']',
                r'access[_-]?key\s*=\s*["\'][^"\']+["\']',
                r'secret[_-]?key\s*=\s*["\'][^"\']+["\']',
            ],
            "internal_ips": [
                r'172\.\d{1,3}\.\d{1,3}\.\d{1,3}',
                r'192\.168\.\d{1,3}\.\d{1,3}',
                r'10\.\d{1,3}\.\d{1,3}\.\d{1,3}',
                r'127\.0\.0\.1',
                r'localhost',
            ],
            "company_domains": [
                r'chj\.cloud',
                r'lixiang',
                r'理想',
                r'saos',
                r'crm',
                r'内部',
                r'internal',
                r'private',
            ],
            "absolute_paths": [
                r'/home/ops/',
                r'/lpai/',
                r'/chj/',
                r'C:\\',
                r'D:\\',
            ],
            "emails_phones": [
                r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
                r'\b1[3-9]\d{9}\b',
                r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
            ],
            "database_credentials": [
                r'mysql\+pymysql://[^:]+:[^@]+@',
                r'postgresql://[^:]+:[^@]+@',
                r'mongodb://[^:]+:[^@]+@',
            ]
        }

        # 排除的目录和文件
        self.exclude_dirs = {
            '.git', '__pycache__', 'venv', '.venv', 'node_modules',
            '.idea', '.vscode', 'build', 'dist', '*.egg-info'
        }

        self.exclude_files = {
            'security_check.py',  # 自引用
        }

        # 扫描的文件扩展名
        self.scan_extensions = {
            '.py', '.yaml', '.yml', '.json', '.txt', '.md',
            '.env', '.cfg', '.conf', '.ini', '.toml'
        }

    def scan_file(self, file_path: Path) -> Dict[str, List[Dict[str, Any]]]:
        """扫描单个文件"""
        findings = {category: [] for category in self.sensitive_patterns}

        try:
            # 读取文件内容
            content = file_path.read_text(encoding='utf-8', errors='ignore')

            # 检查每个模式
            for category, patterns in self.sensitive_patterns.items():
                for pattern in patterns:
                    matches = re.finditer(pattern, content, re.IGNORECASE)
                    for match in matches:
                        # 跳过一些误报
                        if self._is_false_positive(match.group(), file_path.name):
                            continue

                        findings[category].append({
                            "line": self._get_line_number(content, match.start()),
                            "match": match.group(),
                            "context": self._get_context(content, match.start(), match.end())
                        })

        except Exception as e:
            print(f"错误扫描文件 {file_path}: {e}")

        return findings

    def scan_directory(self) -> Dict[str, Dict[str, List[Dict[str, Any]]]]:
        """扫描整个目录"""
        all_findings = {}

        for file_path in self.root_dir.rglob("*"):
            if self._should_scan(file_path):
                findings = self.scan_file(file_path)
                # 只保留有发现的文件
                if any(findings.values()):
                    rel_path = str(file_path.relative_to(self.root_dir))
                    all_findings[rel_path] = findings

        return all_findings

    def _should_scan(self, file_path: Path) -> bool:
        """判断是否应该扫描该文件"""
        # 必须是文件
        if not file_path.is_file():
            return False

        # 检查扩展名
        if file_path.suffix.lower() not in self.scan_extensions:
            return False

        # 检查排除的文件名
        if file_path.name in self.exclude_files:
            return False

        # 检查排除的目录
        for part in file_path.parts:
            if part in self.exclude_dirs:
                return False

        return True

    def _is_false_positive(self, match: str, filename: str) -> bool:
        """判断是否为误报"""
        # 示例文件中的占位符
        example_placeholders = {
            "your_redis_password",
            "username", "password",
            "localhost", "127.0.0.1",
            "example.com", "test.com"
        }

        # 检查是否是占位符
        for placeholder in example_placeholders:
            if placeholder in match.lower():
                return True

        # 检查是否是示例配置文件
        if filename.endswith('.example') or '.example.' in filename:
            return True

        # 检查是否是环境变量引用
        if match.startswith('${') or match.startswith('{{'):
            return True

        return False

    def _get_line_number(self, content: str, position: int) -> int:
        """获取位置对应的行号"""
        return content[:position].count('\n') + 1

    def _get_context(self, content: str, start: int, end: int, context_lines: int = 2) -> str:
        """获取匹配内容的上下文"""
        lines = content.split('\n')
        line_num = self._get_line_number(content, start)

        start_line = max(0, line_num - context_lines - 1)
        end_line = min(len(lines), line_num + context_lines)

        context = []
        for i in range(start_line, end_line):
            prefix = ">>> " if i + 1 == line_num else "    "
            context.append(f"{prefix}{i+1}: {lines[i]}")

        return '\n'.join(context)

    def generate_report(self, findings: Dict[str, Dict[str, List[Dict[str, Any]]]]) -> str:
        """生成报告"""
        report_lines = ["# 安全扫描报告", ""]

        total_issues = 0
        files_with_issues = 0

        for file_path, file_findings in sorted(findings.items()):
            file_issues = sum(len(issues) for issues in file_findings.values())
            if file_issues > 0:
                total_issues += file_issues
                files_with_issues += 1

                report_lines.append(f"## 📄 {file_path}")
                report_lines.append(f"发现 **{file_issues}** 个问题")
                report_lines.append("")

                for category, issues in file_findings.items():
                    if issues:
                        report_lines.append(f"### {category.replace('_', ' ').title()}")
                        for issue in issues:
                            report_lines.append(f"**行 {issue['line']}**: `{issue['match']}`")
                            report_lines.append("```")
                            report_lines.append(issue['context'])
                            report_lines.append("```")
                            report_lines.append("")

        # 摘要
        summary = [
            "# 扫描摘要",
            "",
            f"**扫描时间**: {self._get_timestamp()}",
            f"**扫描目录**: {self.root_dir}",
            f"**扫描文件数**: {self._count_files()}",
            f"**发现问题文件**: {files_with_issues}",
            f"**总问题数**: {total_issues}",
            "",
            "## 问题分类统计"
        ]

        # 分类统计
        category_stats = {}
        for file_findings in findings.values():
            for category, issues in file_findings.items():
                if issues:
                    category_stats[category] = category_stats.get(category, 0) + len(issues)

        for category, count in sorted(category_stats.items()):
            summary.append(f"- {category.replace('_', ' ').title()}: {count}")

        summary.append("")

        # 建议
        if total_issues == 0:
            summary.append("🎉 **恭喜！未发现安全问题。**")
        else:
            summary.append("## 🔧 修复建议")
            summary.append("")
            summary.append("1. **硬编码密码**: 使用环境变量或配置管理")
            summary.append("2. **内部IP**: 替换为配置项或域名")
            summary.append("3. **公司信息**: 移除或替换为通用术语")
            summary.append("4. **绝对路径**: 使用相对路径或配置变量")
            summary.append("5. **联系信息**: 移除或替换为占位符")
            summary.append("")
            summary.append("查看详细报告获取具体位置。")

        # 合并报告
        full_report = "\n".join(summary) + "\n\n---\n\n" + "\n".join(report_lines)

        return full_report

    def _get_timestamp(self) -> str:
        """获取时间戳"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _count_files(self) -> int:
        """统计扫描的文件数量"""
        count = 0
        for file_path in self.root_dir.rglob("*"):
            if self._should_scan(file_path):
                count += 1
        return count

    def save_report(self, report: str, output_file: str = "security_scan_report.md"):
        """保存报告到文件"""
        output_path = self.root_dir / output_file
        output_path.write_text(report, encoding='utf-8')
        print(f"报告已保存到: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="安全扫描工具")
    parser.add_argument("--dir", default=".", help="扫描目录（默认当前目录）")
    parser.add_argument("--output", default="security_scan_report.md", help="输出文件")
    parser.add_argument("--verbose", action="store_true", help="详细输出")

    args = parser.parse_args()

    print("🔍 开始安全扫描...")
    scanner = SecurityScanner(args.dir)

    print("📁 扫描文件中...")
    findings = scanner.scan_directory()

    print("📊 生成报告...")
    report = scanner.generate_report(findings)

    print("💾 保存报告...")
    scanner.save_report(report, args.output)

    # 统计信息
    total_issues = 0
    for file_findings in findings.values():
        for issues in file_findings.values():
            total_issues += len(issues)

    if total_issues == 0:
        print("✅ 扫描完成：未发现安全问题")
    else:
        print(f"⚠️  扫描完成：发现 {total_issues} 个问题")
        print(f"📄 详细报告：{args.output}")


if __name__ == "__main__":
    main()