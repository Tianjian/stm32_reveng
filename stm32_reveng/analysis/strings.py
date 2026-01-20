"""
String extraction and analysis.
"""

import re
import json
from typing import List, Dict, Any
from collections import defaultdict


class StringExtractor:
    """Extract and analyze strings from firmware."""

    ASCII_PATTERN = rb"[\x20-\x7e]{%d,}"
    UTF16_PATTERN = rb"(?:[\x20-\x7e]\x00){%d,}"
    # UTF-8 Chinese: E4-E9 (first byte) followed by 2 bytes in 80-BF range
    UTF8_CN_PATTERN = rb"[\xE4-\xE9][\x80-\xBF]{2}"
    # GBK Chinese: double-byte, first byte in 81-FE, second in 40-FE (except 7F)
    GBK_CN_PATTERN = rb"[\x81-\xFE][\x40-\xFE]"

    def __init__(self, firmware, prefer_gbk: bool = True):
        """Initialize string extractor.

        Args:
            firmware: Firmware object
            prefer_gbk: Whether to prefer GBK over UTF-8 for Chinese strings (default: True)
        """
        self.firmware = firmware
        self.prefer_gbk = prefer_gbk

    def extract_ascii(self, min_len: int = 4) -> List[Dict[str, Any]]:
        """Extract ASCII strings.

        Args:
            min_len: Minimum string length

        Returns:
            List of string entries with address and value
        """
        pattern = self.ASCII_PATTERN % min_len
        matches = re.finditer(pattern, self.firmware.data)

        results = []
        for match in matches:
            string = match.group().decode('ascii', errors='ignore')
            offset = match.start()
            addr = self._offset_to_addr(offset)

            results.append({
                'address': addr,
                'offset': offset,
                'value': string,
                'encoding': 'ascii',
                'length': len(string),
            })

        return results

    def extract_utf16(self, min_len: int = 4) -> List[Dict[str, Any]]:
        """Extract UTF-16 LE strings.

        Args:
            min_len: Minimum string length (characters)

        Returns:
            List of string entries with address and value
        """
        pattern = self.UTF16_PATTERN % min_len
        matches = re.finditer(pattern, self.firmware.data)

        results = []
        for match in matches:
            string = match.group().decode('utf-16le', errors='ignore')
            string = string.rstrip('\x00')
            offset = match.start()
            addr = self._offset_to_addr(offset)

            results.append({
                'address': addr,
                'offset': offset,
                'value': string,
                'encoding': 'utf-16le',
                'length': len(string),
            })

        return results

    def extract_utf8_chinese(self, min_len: int = 2) -> List[Dict[str, Any]]:
        """Extract UTF-8 Chinese strings.

        Args:
            min_len: Minimum string length (Chinese characters)

        Returns:
            List of string entries with address and value
        """
        # Find sequences of UTF-8 Chinese characters
        pattern = rb"(?:" + self.UTF8_CN_PATTERN + rb"){" + str(min_len).encode() + rb",}"
        matches = re.finditer(pattern, self.firmware.data)

        results = []
        for match in matches:
            try:
                string = match.group().decode('utf-8', errors='strict')
                offset = match.start()
                addr = self._offset_to_addr(offset)

                # Validate: check if characters are in CJK ranges
                if not self._is_valid_chinese_string(string):
                    continue

                results.append({
                    'address': addr,
                    'offset': offset,
                    'value': string,
                    'encoding': 'utf-8-cn',
                    'length': len(string),
                })
            except UnicodeDecodeError:
                continue

        return results

    def extract_gbk_chinese(self, min_len: int = 2) -> List[Dict[str, Any]]:
        """Extract GBK/GB2312 Chinese strings.

        Args:
            min_len: Minimum string length (Chinese characters)

        Returns:
            List of string entries with address and value
        """
        # Find sequences of GBK Chinese characters
        pattern = rb"(?:" + self.GBK_CN_PATTERN + rb"){" + str(min_len).encode() + rb",}"
        matches = re.finditer(pattern, self.firmware.data)

        results = []
        for match in matches:
            try:
                string = match.group().decode('gbk', errors='strict')
                offset = match.start()
                addr = self._offset_to_addr(offset)

                # Validate: check if characters are in CJK ranges
                if not self._is_valid_chinese_string(string):
                    continue

                results.append({
                    'address': addr,
                    'offset': offset,
                    'value': string,
                    'encoding': 'gbk',
                    'length': len(string),
                })
            except (UnicodeDecodeError, LookupError):
                continue

        return results

    def detect_encoding(self, offset: int, length: int) -> str:
        """Detect most likely encoding for a byte sequence.

        Args:
            offset: Starting offset in firmware data
            length: Length of byte sequence to check

        Returns:
            Detected encoding ('gbk', 'utf-8', or 'unknown')
        """
        if offset + length > len(self.firmware.data):
            return 'unknown'

        data = self.firmware.data[offset:offset + length]

        # Check for GBK pattern: high byte (81-FE) followed by second byte (40-FE)
        gbk_score = 0
        i = 0
        while i + 1 < len(data):
            b1 = data[i]
            b2 = data[i + 1]
            # GBK double-byte pattern
            if 0x81 <= b1 <= 0xFE and 0x40 <= b2 <= 0xFE and b2 != 0x7F:
                gbk_score += 1
                i += 2
            else:
                i += 1

        # Check for UTF-8 Chinese pattern: E4-E9 followed by 80-BF, 80-BF
        utf8_score = 0
        i = 0
        while i + 2 < len(data):
            b1 = data[i]
            b2 = data[i + 1]
            b3 = data[i + 2]
            # UTF-8 3-byte Chinese pattern
            if 0xE4 <= b1 <= 0xE9 and 0x80 <= b2 <= 0xBF and 0x80 <= b3 <= 0xBF:
                utf8_score += 1
                i += 3
            else:
                i += 1

        # Normalize scores by expected patterns
        max_gbk_patterns = length // 2
        max_utf8_patterns = length // 3
        gbk_ratio = gbk_score / max_gbk_patterns if max_gbk_patterns > 0 else 0
        utf8_ratio = utf8_score / max_utf8_patterns if max_utf8_patterns > 0 else 0

        # Decision logic
        if gbk_ratio > 0.5 and gbk_ratio >= utf8_ratio:
            return 'gbk'
        elif utf8_ratio > 0.5:
            return 'utf-8'
        elif gbk_score > utf8_score and gbk_score > 0:
            return 'gbk'
        elif utf8_score > 0:
            return 'utf-8'
        else:
            return 'unknown'

    def extract_all(self, min_len: int = 4, enable_chinese: bool = True) -> List[Dict[str, Any]]:
        """Extract all string types.

        Args:
            min_len: Minimum string length
            enable_chinese: Whether to extract Chinese strings (UTF-8 and GBK)

        Returns:
            Combined list of all strings
        """
        results = []
        results.extend(self.extract_ascii(min_len))
        results.extend(self.extract_utf16(min_len))

        if enable_chinese:
            # For Chinese, use half the min_len since they are wider characters
            chinese_min_len = max(2, min_len // 2)

            # Extract both UTF-8 and GBK strings
            utf8_strings = self.extract_utf8_chinese(chinese_min_len)
            gbk_strings = self.extract_gbk_chinese(chinese_min_len)

            # Use encoding detection to deduplicate and prioritize
            results.extend(self._deduplicate_chinese_strings(utf8_strings, gbk_strings))

        return results

    def _deduplicate_chinese_strings(self, utf8_strings: List[Dict[str, Any]],
                                     gbk_strings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Deduplicate Chinese strings using encoding detection.

        Args:
            utf8_strings: List of UTF-8 extracted strings
            gbk_strings: List of GBK extracted strings

        Returns:
            Deduplicated list with preferred encoding for each address
        """
        # Build lookup: address -> (encoding, string entry)
        address_map = {}

        for entry in utf8_strings:
            addr = entry['offset']
            if addr not in address_map:
                address_map[addr] = {'utf-8-cn': entry}
            else:
                address_map[addr]['utf-8-cn'] = entry

        for entry in gbk_strings:
            addr = entry['offset']
            if addr not in address_map:
                address_map[addr] = {'gbk': entry}
            else:
                address_map[addr]['gbk'] = entry

        # Build deduplicated result list
        deduped = []

        # For each address, decide which encoding to use
        for addr, entries in address_map.items():
            has_utf8 = 'utf-8-cn' in entries
            has_gbk = 'gbk' in entries

            if has_gbk and has_utf8:
                # Both encodings match this address - use detection
                utf8_entry = entries['utf-8-cn']
                gbk_entry = entries['gbk']

                # Detect which encoding is more likely
                detected = self.detect_encoding(addr, utf8_entry['length'])

                if detected == 'gbk' or (detected == 'unknown' and self.prefer_gbk):
                    deduped.append(gbk_entry)
                else:
                    deduped.append(utf8_entry)
            elif has_gbk:
                deduped.append(entries['gbk'])
            elif has_utf8:
                deduped.append(entries['utf-8-cn'])

        return deduped

    def categorize(self, strings: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """Categorize strings by type.

        Args:
            strings: List of string entries

        Returns:
            Dictionary mapping category to list of strings
        """
        categories = {
            'urls': [],
            'paths': [],
            'errors': [],
            'protocols': [],
            'versions': [],
            'emails': [],
            'chinese': [],
            'other': [],
        }

        for entry in strings:
            value = entry['value']
            encoding = entry.get('encoding', 'ascii')

            # Chinese strings (UTF-8 or GBK)
            if encoding in ['utf-8-cn', 'gbk']:
                categories['chinese'].append(entry)
            # URLs
            elif re.match(r'https?://', value, re.IGNORECASE):
                categories['urls'].append(entry)
            # File paths
            elif re.match(r'[/\\]', value):
                categories['paths'].append(entry)
            # Error messages
            elif any(keyword in value.lower() for keyword in ['error', 'fail', 'exception']):
                categories['errors'].append(entry)
            # Protocol keywords
            elif any(keyword in value.upper() for keyword in ['HTTP', 'FTP', 'TCP', 'UDP', 'UART', 'SPI', 'I2C']):
                categories['protocols'].append(entry)
            # Version numbers
            elif re.match(r'v?\d+\.\d+', value):
                categories['versions'].append(entry)
            # Email addresses
            elif '@' in value:
                categories['emails'].append(entry)
            else:
                categories['other'].append(entry)

        return categories

    def find_keywords(self, keywords: List[str]) -> Dict[str, int]:
        """Find specific keywords in strings.

        Args:
            keywords: List of keywords to search

        Returns:
            Dictionary mapping keyword to count
        """
        strings = self.extract_ascii()
        counts = defaultdict(int)

        for entry in strings:
            for keyword in keywords:
                if keyword.lower() in entry['value'].lower():
                    counts[keyword] += 1

        return dict(counts)

    def _offset_to_addr(self, offset: int) -> int:
        """Convert offset to virtual address.

        Args:
            offset: Offset in firmware data

        Returns:
            Virtual address
        """
        if self.firmware.sections:
            base_addr = self.firmware.sections[0]['addr']
            return base_addr + offset
        return offset

    def _is_valid_chinese_string(self, string: str, threshold: float = 0.6) -> bool:
        """Validate if a string is likely a valid Chinese string.

        Args:
            string: String to validate
            threshold: Minimum ratio of valid CJK characters (default: 0.6)

        Returns:
            True if string is likely valid Chinese text
        """
        if len(string) < 2:
            return False

        # Common CJK Unified Ideographs ranges (most common Chinese characters)
        # Restrict to common ranges to avoid rare characters
        cjk_common_ranges = [
            (0x4E00, 0x9FFF),      # CJK Unified Ideographs (most common)
            (0x3400, 0x4DBF),      # CJK Unified Ideographs Extension A
            (0x3000, 0x303F),      # CJK Symbols and Punctuation
            (0xFF00, 0xFFEF),      # Halfwidth and Fullwidth Forms
        ]

        # Common Chinese punctuation marks (full-width)
        common_punctuation = set('，。？！；：""''（）《》【】…—、')

        # Common Chinese characters (top 500 most frequent for validation)
        common_chinese_sample = set(
            '的一是在不了有和人这中大为上个国我以要他时来用们生到作地于出就分对成会可主发年动同工也能下过子说产种面而方后多定行学法所民得经十三之进着等部度家电力里如水化高自二理起小物现实加量都两体制机当使点从业本去把性好应开它合还因由其些然前外天政四日那社义事平形相全表间样与关各重新线内数正心反你明看原又么利比或但质气第向道命此变条只没结解问意建月公无系军很情者最立代想已通并提直题党程展五果料象员革位入常文总次品式活设及管特件长求老头基资边流路级少图山统接知较将组见计别她手角期根论运农指几九区强放决西被干做必战先回则任取据处队南给色光门即保治北造百规热领七海口东导器压志世金增争济阶油思术极交受联什认六共权收证改张象完却究支群市音强继续'
        )

        # Reject strings containing rare CJK extensions (Extension A is acceptable)
        # Completely reject characters from Extension B-F and beyond
        cjk_rare_ranges = [
            (0x20000, 0x2A6DF),    # CJK Unified Ideographs Extension B
            (0x2A700, 0x2B73F),    # CJK Unified Ideographs Extension C
            (0x2B740, 0x2B81F),    # CJK Unified Ideographs Extension D
            (0x2B820, 0x2CEAF),    # CJK Unified Ideographs Extension E
            (0x2CEB0, 0x2EBEF),    # CJK Unified Ideographs Extension F
        ]

        cjk_common_count = 0
        cjk_rare_count = 0
        punctuation_count = 0
        uncommon_char_count = 0
        traditional_char_count = 0
        total_chars = len(string)
        unique_chars = set()

        # Track consecutive CJK characters
        max_consecutive_cjk = 0
        current_consecutive = 0

        for char in string:
            code = ord(char)
            unique_chars.add(char)

            # Check if character is in CJK ranges
            is_common_cjk = any(start <= code <= end for start, end in cjk_common_ranges)
            is_rare_cjk = any(start <= code <= end for start, end in cjk_rare_ranges)
            is_punctuation = char in common_punctuation
            is_common_chinese = char in common_chinese_sample

            if is_rare_cjk:
                # Reject immediately if any rare extension character found
                return False
            elif is_common_cjk:
                cjk_common_count += 1
                current_consecutive += 1
                max_consecutive_cjk = max(max_consecutive_cjk, current_consecutive)

                # Check if it's an uncommon character (not in top 500 sample)
                if not is_common_chinese and code > 0x9FFF:
                    uncommon_char_count += 1
            elif is_punctuation:
                punctuation_count += 1
                current_consecutive = 0  # Reset on punctuation
            else:
                current_consecutive = 0

        # Calculate ratio of CJK characters
        cjk_ratio = (cjk_common_count + cjk_rare_count) / total_chars

        # Requirement 1: At least threshold% of characters must be CJK
        if cjk_ratio < threshold:
            return False

        # Requirement 2: Must have either common punctuation OR consecutive CJK characters
        has_punctuation = punctuation_count > 0
        has_consecutive_cjk = max_consecutive_cjk >= 2

        if not (has_punctuation or has_consecutive_cjk):
            return False

        # Requirement 3: Reject strings with too many uncommon characters (>30%)
        if cjk_common_count > 0:
            uncommon_ratio = uncommon_char_count / cjk_common_count
            if uncommon_ratio > 0.3:
                return False

        # Requirement 4: Reject strings with very low character variety (repeated patterns)
        if len(unique_chars) < max(2, len(string) * 0.4):
            return False

        return True

    def filter_with_llm(self, strings: List[Dict[str, Any]], llm_analyzer,
                       min_confidence: float = 0.7) -> List[Dict[str, Any]]:
        """Filter strings using LLM to keep only meaningful English and Chinese text.

        Args:
            strings: List of string entries to filter
            llm_analyzer: LLMAnalyzer instance
            min_confidence: Minimum confidence threshold (default: 0.7, higher means stricter filtering)

        Returns:
            Filtered list of valid strings
        """
        if not strings:
            return []

        # Separate ASCII and non-ASCII strings for batch processing
        # Group by encoding for more efficient LLM prompts
        ascii_strings = []
        chinese_strings = []
        other_strings = []

        for entry in strings:
            encoding = entry.get('encoding', 'ascii')
            if encoding == 'ascii':
                ascii_strings.append(entry)
            elif encoding in ['utf-8-cn', 'gbk']:
                chinese_strings.append(entry)
            else:
                other_strings.append(entry)

        # Pre-filter: remove obvious garbage before LLM analysis
        ascii_prefiltered = self._prefilter_strings(ascii_strings)
        chinese_prefiltered = self._prefilter_strings(chinese_strings)
        other_prefiltered = self._prefilter_strings(other_strings)

        filtered = []

        # Filter ASCII strings
        if ascii_prefiltered:
            batch_size = 50
            for i in range(0, len(ascii_prefiltered), batch_size):
                batch = ascii_prefiltered[i:i + batch_size]
                batch_result = self._filter_batch_with_llm(batch, llm_analyzer, min_confidence, lang='english')
                filtered.extend(batch_result)

        # Filter Chinese strings
        if chinese_prefiltered:
            batch_size = 40  # Smaller batch for Chinese due to character width
            for i in range(0, len(chinese_prefiltered), batch_size):
                batch = chinese_prefiltered[i:i + batch_size]
                batch_result = self._filter_batch_with_llm(batch, llm_analyzer, min_confidence, lang='chinese')
                filtered.extend(batch_result)

        # Filter other strings (use English criteria as fallback)
        if other_prefiltered:
            batch_size = 50
            for i in range(0, len(other_prefiltered), batch_size):
                batch = other_prefiltered[i:i + batch_size]
                batch_result = self._filter_batch_with_llm(batch, llm_analyzer, min_confidence, lang='english')
                filtered.extend(batch_result)

        return filtered

    def _prefilter_strings(self, strings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Pre-filter strings to remove obvious garbage before LLM analysis.

        Args:
            strings: List of string entries to pre-filter

        Returns:
            Pre-filtered list of strings
        """
        filtered = []
        for entry in strings:
            value = entry['value']
            encoding = entry.get('encoding', 'ascii')

            # Skip empty strings
            if not value or not value.strip():
                continue

            # For ASCII strings, apply more aggressive pre-filtering
            if encoding == 'ascii':
                # Must have at least one letter (a-z or A-Z)
                if not re.search(r'[a-zA-Z]', value):
                    continue

                # Skip strings that are just numbers
                if re.match(r'^\d+$', value):
                    continue

                # Skip single characters (unless they are meaningful)
                if len(value) == 1 and value.lower() not in {'x', 'y', 'n', 's'}:
                    continue

                # Skip obviously repetitive patterns
                if len(set(value)) <= 2 and len(value) > 3:
                    continue

                # Skip strings with too many non-printable or special characters
                special_char_count = sum(1 for c in value if not c.isalnum() and c not in '._-/@: ')
                if special_char_count > len(value) * 0.5:
                    continue

            filtered.append(entry)

        return filtered

    def _build_english_filter_prompt(self, strings_text: str) -> str:
        """Build LLM prompt for English string filtering.

        Args:
            strings_text: Formatted string list

        Returns:
            Filter prompt for LLM
        """
        return f"""You are analyzing strings extracted from firmware. Your task is to identify which strings are meaningful English text and filter out garbage data.

Strings to analyze:
{strings_text}

For each string, evaluate it and provide:
1. **Valid**: true/false - whether string is meaningful English text
2. **Confidence**: 0.0-1.0 - how confident you are in your judgment
3. **Reason**: brief explanation of your decision

Mark strings as VALID (true) only if they meet ALL of these criteria for English text:

**MUST contain English words:**
- At least one complete English word (e.g., "error", "start", "configuration", "system")
- Valid technical terms (e.g., "UART", "GPIO", "firmware", "buffer", "register")
- Proper nouns or product names
- File paths, URLs, or domain names
- Version numbers with text (e.g., "v1.0", "version 2.3")

**MUST be readable:**
- Words should follow English spelling patterns
- Vowels (a, e, i, o, u) should appear in most English words (except abbreviations)
- Avoid random keyboard mashing patterns like "qwer", "asdf", "zxcv"

**MUST be meaningful:**
- At least 3 characters for English text
- Not single random letters like "a", "x" (unless meaningful like "x" for coordinate)
- Not repeated patterns like "aaaa", "123123", "xxx"
- Not just numbers or special characters

Mark strings as INVALID (false) if they are:
- Random ASCII character sequences (e.g., "qwer", "asdf", "ghjk")
- Single random letters without clear meaning (e.g., "a", "b", "k" in isolation)
- Repeated characters or patterns (e.g., "aaaa", "zzzz", "123123")
- Gibberish or nonsense that looks like text but isn't meaningful
- Very short fragments (< 3 chars) without clear meaning
- Character combinations that don't form recognizable words
- Just numbers without any letters (e.g., "12345", "007")
- Binary data interpreted as ASCII (often has strange character distributions)

**Confidence Guidelines:**
- 0.9-1.0: Clearly valid English word/phrase with no ambiguity
- 0.7-0.9: Likely valid, follows English patterns, minor ambiguity
- 0.5-0.7: Borderline case, could be valid or garbage
- 0.3-0.5: Probably garbage, slight possibility of being meaningful
- 0.0-0.3: Clearly garbage data

IMPORTANT:
- Be VERY STRICT with filtering
- When in doubt, mark as INVALID (lower confidence)
- Prefer filtering out borderline strings over including garbage
- Look for English letter patterns (consonant-vowel combinations)
- Check for common English word suffixes/prefixes

Return your answer as a JSON list with this exact format:
[
  {{"index": 0, "valid": true, "confidence": 0.95, "reason": "Valid English word: configuration"}},
  {{"index": 1, "valid": false, "confidence": 0.1, "reason": "Random keyboard sequence: qwer"}},
  ...
]

Only return JSON array, nothing else."""

    def _build_chinese_filter_prompt(self, strings_text: str) -> str:
        """Build LLM prompt for Chinese string filtering.

        Args:
            strings_text: Formatted string list

        Returns:
            Filter prompt for LLM
        """
        return f"""你正在分析从固件中提取的中文字符串。你的任务是识别哪些字符串是有意义的中文文本，过滤掉无意义的数据。

待分析的字符串：
{strings_text}

对于每个字符串，请评估并提供：
1. **Valid**: true/false - 字符串是否为有意义的中文文本
2. **Confidence**: 0.0-1.0 - 你对判断的置信度
3. **Reason**: 你的决策简要说明

只有满足以下所有条件时才标记为 VALID (true)：

**必须是常用的中文词汇和短语：**
- 使用常见的中文字符（如"启动"、"成功"、"失败"、"连接"等）
- 具有明确含义的词组或句子
- 常见的技术术语（如"配置"、"设置"、"数据"、"系统"等）
- 完整的提示信息或状态文本

**必须是可读的中文：**
- 字符应该是常见的简体中文字符
- 避免生僻字、异体字或非常用字
- 字符之间应该能组成有意义的词组或句子

**必须是有意义的：**
- 至少包含2个中文字符
- 不是随机的汉字堆砌
- 不是重复的模式（如"啊啊啊"、"哈哈哈"）
- 不是乱码或错误的编码结果

标记为 INVALID (false) 的情况：
- 包含生僻字、异体字或不常见字符
- 随机的汉字序列，无法组成有意义的词组
- 单个汉字（除非有明确独立含义如"开"、"关"）
- 重复字符或模式（如"啊啊啊"、"哈哈哈"、"哈哈哈"）
- 乱码或看起来像中文但无实际意义的字符串
- 中英文混合的乱码
- 二进制数据误解释为中文（通常有奇怪的字符分布）
- 简体字和繁体字混杂且无规律的字符串

**置信度指南：**
- 0.9-1.0: 明确是常见的中文词汇/短语，无歧义
- 0.7-0.9: 可能是有效的中文，使用常见字符，有轻微歧义
- 0.5-0.7: 边界情况，可能是有效的中文也可能是乱码
- 0.3-0.5: 可能是乱码，有轻微可能性是有意义的
- 0.0-0.3: 明显是乱码数据

重要提示：
- 严格过滤
- 有疑问时标记为 INVALID（低置信度）
- 宁可过滤掉边界字符串也不要包含乱码
- 检查是否为常见的中文字符
- 检查字符是否组成常见的词组
- 识别常见的中文词语模式和搭配

以JSON格式返回你的答案，格式如下：
[
  {{"index": 0, "valid": true, "confidence": 0.95, "reason": "常见中文词汇：启动成功"}},
  {{"index": 1, "valid": false, "confidence": 0.1, "reason": "包含生僻字和随机汉字组合"}},
  ...
]

只返回JSON数组，不要包含其他内容。"""

    def _filter_batch_with_llm(self, batch: List[Dict[str, Any]],
                              llm_analyzer, min_confidence: float, lang: str = 'english') -> List[Dict[str, Any]]:
        """Filter a batch of strings using LLM.

        Args:
            batch: Batch of string entries
            llm_analyzer: LLMAnalyzer instance
            min_confidence: Minimum confidence threshold
            lang: Language to filter ('english' or 'chinese')

        Returns:
            Filtered list for this batch
        """
        # Format strings for LLM prompt
        strings_text = "\n".join(
            f"{idx}: {entry['value']}"
            for idx, entry in enumerate(batch)
        )

        # Build filter prompt based on language
        if lang == 'chinese':
            filter_prompt = self._build_chinese_filter_prompt(strings_text)
        else:
            filter_prompt = self._build_english_filter_prompt(strings_text)

        try:
            # Call LLM using the analyzer's generate method
            response = llm_analyzer.llm.generate(filter_prompt, max_tokens=min(3000, 200 + len(batch) * 40))

            # Parse LLM response
            result_text = response.strip()

            # Extract JSON from response (might be wrapped in markdown code blocks)
            if "```json" in result_text:
                result_text = result_text.split("```json")[1].split("```")[0].strip()
            elif "```" in result_text:
                result_text = result_text.split("```")[1].split("```")[0].strip()

            # Try to fix common JSON formatting issues
            # Remove trailing commas before closing brackets
            result_text = re.sub(r',(\s*[}\]])', r'\1', result_text)
            # Remove any control characters
            result_text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', result_text)

            # Fix single quotes in reason strings - they should be double quotes in JSON
            # Replace single quotes that wrap content but keep escaped quotes intact
            result_text = re.sub(r"'([^']*)'", r'"\1"', result_text)

            filter_results = json.loads(result_text)

            # Filter strings based on LLM response and confidence threshold
            filtered = []
            for result in filter_results:
                idx = result.get('index')
                valid = result.get('valid', False)
                confidence = result.get('confidence', 0.0)
                reason = result.get('reason', '')

                # Apply confidence threshold filtering
                if valid and confidence >= min_confidence and idx < len(batch):
                    entry = batch[idx]
                    entry['valid_reason'] = reason
                    entry['confidence'] = confidence
                    filtered.append(entry)

            return filtered

        except (json.JSONDecodeError, KeyError, AttributeError, Exception) as e:
            # If LLM fails, return empty list (fail-safe - better to have no strings than garbage)
            # Print error for debugging
            print(f"[DEBUG] LLM filter error ({lang}): {type(e).__name__}: {e}")
            if isinstance(e, json.JSONDecodeError):
                # Show the problematic part of the response
                print(f"[DEBUG] LLM response length: {len(result_text)}")
                print(f"[DEBUG] Error position: line {e.lineno}, column {e.colno}")
                print(f"[DEBUG] Response snippet: {result_text[max(0, e.pos-100):min(len(result_text), e.pos+100)]}")
            return []  # Return empty list on failure instead of all batch strings
