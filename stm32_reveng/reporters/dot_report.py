"""
GraphViz DOT report generator for CFG visualization.
"""

from typing import Dict, Any, List


class DOTReporter:
    """Generate GraphViz DOT format for control flow graphs."""

    def __init__(self, firmware_info: Dict[str, Any], analysis_results: Dict[str, Any]):
        """Initialize DOT reporter.

        Args:
            firmware_info: Firmware metadata
            analysis_results: Analysis results
        """
        self.firmware_info = firmware_info
        self.analysis_results = analysis_results

    def generate_function_cfg(self, function_name: str, instructions: List[Dict]) -> str:
        """Generate DOT for a single function CFG.

        Args:
            function_name: Function name
            instructions: List of disassembled instructions

        Returns:
            DOT format string
        """
        # Import here to avoid hard dependency
        try:
            from ..analysis.cfg import CFGAnalyzer
        except ImportError:
            return "# CFG analysis not available"

        firmware = type('Firmware', (), {'sections': []})()
        cfg_analyzer = CFGAnalyzer(firmware)
        cfg = cfg_analyzer.build_function_cfg(instructions)

        lines = [
            f'digraph "{function_name}" {{',
            '  node [shape=box, fontname="Courier", fontsize=10];',
            '  edge [fontname="Courier", fontsize=10];',
            '  rankdir=TB;',
            '  labelloc="t";',
            f'  label="{function_name}\\n{len(instructions)} instructions";',
            '',
        ]

        # Add nodes
        for node in cfg.nodes():
            block_data = cfg.nodes[node]
            instructions_str = "\\l".join(
                f"  0x{i['address']:08x}:  {i['mnemonic']} {i['op_str']}"
                for i in block_data['instructions'][:10]
            )

            if len(block_data['instructions']) > 10:
                instructions_str += "\\l  ..."

            label = f"0x{node:08x}\\l{instructions_str}"
            lines.append(f'  "0x{node:08x}" [label="{label}"];')

        lines.append('')

        # Add edges
        for src, dst in cfg.edges():
            lines.append(f'  "0x{src:08x}" -> "0x{dst:08x}";')

        lines.append('}')
        return '\n'.join(lines)

    def generate_call_graph(self, functions: List[Dict]) -> str:
        """Generate DOT for call graph.

        Args:
            functions: List of function entries

        Returns:
            DOT format string
        """
        lines = [
            'digraph "CallGraph" {',
            '  node [shape=ellipse, fontname="Arial", fontsize=10];',
            '  edge [fontname="Arial", fontsize=10];',
            '  rankdir=LR;',
            '  label="Function Call Graph";',
            '  labelloc="t";',
            '',
        ]

        # Add nodes for functions
        for func in functions:
            name = func.get('name', f"func_{func.get('address', 0):08X}")
            addr = func.get('address', 0)
            complexity = func.get('cyclomatic_complexity', 0)

            # Color code by complexity
            if complexity < 5:
                color = "lightgreen"
            elif complexity < 10:
                color = "yellow"
            else:
                color = "lightcoral"

            lines.append(f'  "{name}" [address="{addr}", fillcolor="{color}", style="filled"];')

        lines.append('')

        # Add edges (would need call analysis data)
        # For now, just add placeholder edges
        lines.append('  # Call edges would be added here')
        lines.append('  # Requires call analysis from CFGAnalyzer')

        lines.append('}')
        return '\n'.join(lines)

    def generate_peripheral_map(self, peripheral_data: Dict[str, Any]) -> str:
        """Generate DOT for peripheral access map.

        Args:
            peripheral_data: Peripheral access information

        Returns:
            DOT format string
        """
        lines = [
            'digraph "PeripheralMap" {',
            '  node [shape=box, fontname="Arial", fontsize=10];',
            '  edge [fontname="Arial", fontsize=10];',
            '  rankdir=LR;',
            '  label="Peripheral Access Map";',
            '  labelloc="t";',
            '',
        ]

        # Create function nodes
        functions = peripheral_data.get('functions', [])
        for func in functions:
            name = func.get('name', 'unknown')
            lines.append(f'  "{name}" [shape=ellipse, color=blue];')

        # Create peripheral nodes
        peripherals = peripheral_data.get('peripherals', {})
        for periph_name in peripherals.keys():
            lines.append(f'  "{periph_name}" [shape=box, color=green];')

        lines.append('')

        # Add edges (would need mapping data)
        lines.append('  # Access edges would be added here')
        lines.append('  # Requires function -> peripheral mapping analysis')

        lines.append('}')
        return '\n'.join(lines)

    def save(self, dot_content: str, filepath: str) -> None:
        """Save DOT content to file.

        Args:
            dot_content: DOT format string
            filepath: Output file path
        """
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(dot_content)
