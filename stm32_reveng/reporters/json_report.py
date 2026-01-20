"""
JSON report generator.
"""

import json
from typing import Dict, Any
from pathlib import Path


class JSONReporter:
    """Generate JSON format reports."""

    def __init__(self, firmware_info: Dict[str, Any], analysis_results: Dict[str, Any]):
        """Initialize JSON reporter.

        Args:
            firmware_info: Firmware metadata
            analysis_results: Analysis results
        """
        self.firmware_info = firmware_info
        self.analysis_results = analysis_results

    def generate(self) -> Dict[str, Any]:
        """Generate JSON report.

        Returns:
            Dictionary ready for JSON serialization
        """
        report = {
            "firmware": self.firmware_info,
            "analysis": self.analysis_results,
            "metadata": {
                "tool": "stm32_reveng",
                "version": "0.1.0",
                "approach": "static_analysis + LLM (no dynamic simulation)",
            },
        }

        return report

    def save(self, filepath: str) -> None:
        """Save JSON report to file.

        Args:
            filepath: Output file path
        """
        report = self.generate()

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

    @staticmethod
    def load(filepath: str) -> Dict[str, Any]:
        """Load JSON report from file.

        Args:
            filepath: Input file path

        Returns:
            Report dictionary
        """
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)

    def pretty_print(self) -> str:
        """Print formatted JSON report.

        Returns:
            Formatted JSON string
        """
        report = self.generate()
        return json.dumps(report, indent=2, ensure_ascii=False)
