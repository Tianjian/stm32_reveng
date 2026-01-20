"""
Control Flow Graph analysis.
"""

from typing import Dict, List, Set, Tuple
import networkx as nx
from collections import defaultdict

from ..core.firmware import Firmware


class CFGAnalyzer:
    """Control Flow Graph analyzer."""

    # Branch instructions
    BRANCH_INSTRUCTIONS = {'b', 'bl', 'bx', 'blx', 'cbz', 'cbnz', 'beq', 'bne',
                           'bhs', 'blo', 'bmi', 'bpl', 'bvs', 'bvc', 'bhi',
                           'bls', 'bge', 'blt', 'bgt', 'ble', 'bal'}

    # Conditional branches
    CONDITIONAL_BRANCHES = {'beq', 'bne', 'bhs', 'blo', 'bmi', 'bpl', 'bvs',
                            'bvc', 'bhi', 'bls', 'bge', 'blt', 'bgt', 'ble',
                            'cbz', 'cbnz'}

    def __init__(self, firmware: Firmware):
        """Initialize CFG analyzer.

        Args:
            firmware: Firmware object
        """
        self.firmware = firmware

    def build_function_cfg(self, instructions: List[Dict]) -> nx.DiGraph:
        """Build CFG for a function.

        Args:
            instructions: List of disassembled instructions

        Returns:
            NetworkX directed graph representing the CFG
        """
        graph = nx.DiGraph()

        # Create nodes for each basic block
        basic_blocks = self._identify_basic_blocks(instructions)
        addr_to_block = {block['start_addr']: block for block in basic_blocks}

        # Add nodes
        for block in basic_blocks:
            graph.add_node(block['start_addr'],
                          size=block['size'],
                          instructions=block['instructions'])

        # Add edges
        for block in basic_blocks:
            last_insn = block['instructions'][-1]
            next_block_start = None

            # Find next sequential block
            for i, next_block in enumerate(basic_blocks):
                if next_block['start_addr'] > block['start_addr']:
                    next_block_start = next_block['start_addr']
                    break

            if last_insn['mnemonic'] in self.BRANCH_INSTRUCTIONS:
                # Branch instruction - add edge to target
                target_addr = self._extract_branch_target(last_insn)
                if target_addr and target_addr in addr_to_block:
                    graph.add_edge(block['start_addr'], target_addr)

                # For conditional branches, also add fallthrough edge
                if last_insn['mnemonic'] in self.CONDITIONAL_BRANCHES:
                    if next_block_start and next_block_start in addr_to_block:
                        graph.add_edge(block['start_addr'], next_block_start)
            else:
                # Sequential - add fallthrough edge
                if next_block_start and next_block_start in addr_to_block:
                    graph.add_edge(block['start_addr'], next_block_start)

        return graph

    def _identify_basic_blocks(self, instructions: List[Dict]) -> List[Dict]:
        """Identify basic blocks from instruction list.

        Args:
            instructions: List of disassembled instructions

        Returns:
            List of basic block dictionaries
        """
        if not instructions:
            return []

        # Find all leaders (start of basic blocks)
        leaders = {instructions[0]['address']}  # First instruction is a leader

        for i, insn in enumerate(instructions):
            # Instruction after a branch is a leader
            if insn['mnemonic'] in self.BRANCH_INSTRUCTIONS:
                if i + 1 < len(instructions):
                    leaders.add(instructions[i + 1]['address'])

            # Branch target is a leader
            target = self._extract_branch_target(insn)
            if target:
                leaders.add(target)

        # Build basic blocks
        basic_blocks = []
        current_block = []

        for insn in instructions:
            if insn['address'] in leaders and current_block:
                # End current block and start new one
                basic_blocks.append({
                    'start_addr': current_block[0]['address'],
                    'size': sum(i['size'] for i in current_block),
                    'instructions': current_block,
                })
                current_block = []

            current_block.append(insn)

        # Add last block
        if current_block:
            basic_blocks.append({
                'start_addr': current_block[0]['address'],
                'size': sum(i['size'] for i in current_block),
                'instructions': current_block,
            })

        return basic_blocks

    def _extract_branch_target(self, insn: Dict) -> int:
        """Extract branch target address.

        Args:
            insn: Instruction dictionary

        Returns:
            Target address or 0 if not a branch
        """
        if insn['mnemonic'] not in self.BRANCH_INSTRUCTIONS:
            return 0

        # Parse op_str for target address
        # Format: "0x08000100" or "r0" or "[r0]"
        op_str = insn['op_str'].strip()

        # Try to parse as hex address
        try:
            return int(op_str, 16)
        except ValueError:
            pass

        # For register-based branches, return 0 (would need register tracking)
        return 0

    def analyze_function(self, instructions: List[Dict]) -> Dict:
        """Analyze function characteristics.

        Args:
            instructions: List of disassembled instructions

        Returns:
            Dictionary with analysis results
        """
        if not instructions:
            return {}

        cfg = self.build_function_cfg(instructions)

        # Count instruction types
        insn_types = defaultdict(int)
        for insn in instructions:
            insn_types[insn['mnemonic']] += 1

        # Identify patterns
        patterns = []
        total_insn = len(instructions)

        # Small function
        if total_insn < 10:
            patterns.append('small_function')

        # Leaf function (no calls)
        if insn_types.get('bl', 0) == 0:
            patterns.append('leaf_function')

        # Loop detection (back edges in CFG)
        for edge in cfg.edges():
            src, dst = edge
            if dst < src:  # Back edge (simplified)
                patterns.append('contains_loop')
                break

        return {
            'total_instructions': total_insn,
            'basic_blocks': len(cfg.nodes),
            'edges': len(cfg.edges),
            'cyclomatic_complexity': len(cfg.edges) - len(cfg.nodes) + 2,
            'instruction_types': dict(insn_types),
            'patterns': patterns,
            'entry_point': instructions[0]['address'],
            'exit_points': self._find_exit_points(instructions, cfg),
        }

    def _find_exit_points(self, instructions: List[Dict], cfg: nx.DiGraph) -> List[int]:
        """Find function exit points.

        Args:
            instructions: List of disassembled instructions
            cfg: Control flow graph

        Returns:
            List of exit point addresses
        """
        exit_points = []

        # Find blocks that end with return or have no outgoing edges
        for node in cfg.nodes():
            if cfg.out_degree(node) == 0:
                exit_points.append(node)

        # Also find explicit return instructions
        for insn in instructions:
            if insn['mnemonic'] in ['bx lr', 'pop', 'mov pc, lr']:
                exit_points.append(insn['address'])

        return sorted(set(exit_points))

    def export_dot(self, cfg: nx.DiGraph, func_name: str = "function") -> str:
        """Export CFG to GraphViz DOT format.

        Args:
            cfg: Control flow graph
            func_name: Function name for labeling

        Returns:
            DOT format string
        """
        lines = [
            f'digraph "{func_name}" {{',
            '  node [shape=box, fontname="Courier"];',
            '  rankdir=TB;',
            '',
        ]

        # Add nodes
        for node in cfg.nodes():
            block_data = cfg.nodes[node]
            label = f"0x{node:08x}\\n{len(block_data['instructions'])} instrs"
            lines.append(f'  "0x{node:08x}" [label="{label}"];')

        lines.append('')

        # Add edges
        for src, dst in cfg.edges():
            lines.append(f'  "0x{src:08x}" -> "0x{dst:08x}";')

        lines.append('}')
        return '\n'.join(lines)
