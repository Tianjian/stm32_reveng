"""
Markdown report generator.
"""

from typing import Dict, Any, List
from datetime import datetime


class MarkdownReporter:
    """Generate Markdown format reports."""

    def __init__(self, firmware_info: Dict[str, Any], analysis_results: Dict[str, Any]):
        """Initialize Markdown reporter.

        Args:
            firmware_info: Firmware metadata
            analysis_results: Analysis results
        """
        self.firmware_info = firmware_info
        self.analysis_results = analysis_results

    def generate(self) -> str:
        """Generate Markdown report.

        Returns:
            Markdown string
        """
        lines = []

        # Title
        lines.append("# STM32 Firmware Analysis Report")
        lines.append("")
        lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"**Tool:** stm32_reveng v0.1.0")
        lines.append(f"**Approach:** Static Analysis + LLM (no dynamic simulation)")
        lines.append("")
        lines.append("---")
        lines.append("")

        # Firmware Information
        lines.append("## Firmware Information")
        lines.append("")
        lines.append("| Property | Value |")
        lines.append("|----------|-------|")
        lines.append(f"| File | `{self.firmware_info.get('filepath', 'N/A')}` |")
        lines.append(f"| Format | `{self.firmware_info.get('format', 'N/A')}` |")
        lines.append(f"| Architecture | `{self.firmware_info.get('architecture', 'N/A')}` |")
        lines.append(f"| Size | {self._format_size(self.firmware_info.get('size', 0))} |")
        lines.append(f"| Entry Point | `0x{self.firmware_info.get('entry_point', 0):08X}` |")
        lines.append(f"| Sections | {self.firmware_info.get('sections', 0)} |")
        lines.append(f"| Symbols | {self.firmware_info.get('symbols', 0)} |")
        lines.append("")

        # Static Analysis
        lines.append("## Static Analysis")
        lines.append("")

        # Functions
        if 'functions' in self.analysis_results:
            lines.append("### Key Functions")
            lines.append("")
            lines.append("| Address | Name | Instructions | Complexity |")
            lines.append("|---------|------|--------------|-------------|")

            for func in self.analysis_results['functions'][:20]:
                addr = func.get('address', 0)
                name = func.get('name', f'func_{addr:08X}')
                insn_count = func.get('total_instructions', 0)
                complexity = func.get('cyclomatic_complexity', 0)
                lines.append(f"| `0x{addr:08X}` | `{name}` | {insn_count} | {complexity} |")

            lines.append("")

        # Strings
        if 'strings' in self.analysis_results:
            lines.append("### Extracted Strings")
            lines.append("")

            strings = self.analysis_results['strings']
            total = len(strings)

            if total > 0:
                lines.append(f"**Total:** {total} strings found")
                lines.append("")
                lines.append("| Address | String | Length |")
                lines.append("|---------|--------|--------|")

                for s in strings[:50]:
                    addr = s.get('address', 0)
                    value = s.get('value', '')[:80]
                    if len(s.get('value', '')) > 80:
                        value += "..."
                    length = s.get('length', 0)
                    lines.append(f"| `0x{addr:08X}` | `{value}` | {length} |")

                if total > 50:
                    lines.append(f"| ... | ... | ... |")

                lines.append("")

        # Peripherals
        if 'peripherals' in self.analysis_results:
            lines.append("### Peripheral Access")
            lines.append("")

            peripherals = self.analysis_results['peripherals']

            if peripherals:
                lines.append("| Peripheral | Read | Write | Registers |")
                lines.append("|------------|-------|-------|------------|")

                for name, info in peripherals.items():
                    read_count = info.get('read_count', 0)
                    write_count = info.get('write_count', 0)
                    regs = ', '.join(info.get('registers', [])[:5])
                    if len(info.get('registers', [])) > 5:
                        regs += "..."
                    lines.append(f"| `{name}` | {read_count} | {write_count} | `{regs}` |")

                lines.append("")

        # CFG Statistics
        if 'cfg_stats' in self.analysis_results:
            lines.append("### Control Flow Analysis")
            lines.append("")
            lines.append(f"- **Total Basic Blocks:** {self.analysis_results['cfg_stats'].get('total_blocks', 0)}")
            lines.append(f"- **Total Functions:** {self.analysis_results['cfg_stats'].get('total_functions', 0)}")
            lines.append(f"- **Average Complexity:** {self.analysis_results['cfg_stats'].get('avg_complexity', 0):.2f}")
            lines.append("")

        # LLM Analysis
        if 'llm_analysis' in self.analysis_results:
            lines.append("## LLM-Assisted Analysis")
            lines.append("")
            lines.append(self.analysis_results['llm_analysis'])
            lines.append("")

        # Security Notes
        if 'security' in self.analysis_results:
            lines.append("## Security Assessment")
            lines.append("")

            security = self.analysis_results['security']

            if 'vulnerabilities' in security:
                lines.append("### Potential Vulnerabilities")
                lines.append("")

                for vuln in security['vulnerabilities']:
                    severity = vuln.get('severity', 'Unknown')
                    description = vuln.get('description', '')
                    lines.append(f"- **[{severity}]** {description}")

                lines.append("")

            if 'recommendations' in security:
                lines.append("### Recommendations")
                lines.append("")

                for rec in security['recommendations']:
                    lines.append(f"- {rec}")

                lines.append("")

        # Footer
        lines.append("---")
        lines.append("")
        lines.append("*Generated by stm32_reveng - Static Analysis + LLM (no dynamic simulation)*")

        return "\n".join(lines)

    def save(self, filepath: str) -> None:
        """Save Markdown report to file.

        Args:
            filepath: Output file path
        """
        report = self.generate()

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report)

    def _format_size(self, size: int) -> str:
        """Format size in human-readable format.

        Args:
            size: Size in bytes

        Returns:
            Formatted string
        """
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.2f} {unit}"
            size /= 1024
        return f"{size:.2f} TB"
