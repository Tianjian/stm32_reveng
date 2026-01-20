#!/bin/bash
# 快速测试脚本

set -e

echo "=========================================="
echo "STM32 固件逆向分析工具 - 快速测试"
echo "=========================================="
echo ""

# 检查依赖
echo "1. 检查依赖..."
python -c "import capstone; print('  ✓ Capstone OK')" 2>/dev/null || echo "  ✗ Capstone 未安装"
python -c "import elftools; print('  ✓ pyelftools OK')" 2>/dev/null || echo "  ✗ pyelftools 未安装"
python -c "import networkx; print('  ✓ networkx OK')" 2>/dev/null || echo "  ✗ networkx 未安装"
python -c "import click; print('  ✓ click OK')" 2>/dev/null || echo "  ✗ click 未安装"
python -c "import rich; print('  ✓ rich OK')" 2>/dev/null || echo "  ✗ rich 未安装"
echo ""

# 创建测试固件
echo "2. 创建测试固件..."
python tests/create_test_firmware.py
echo ""

# 测试版本命令
echo "3. 测试版本命令..."
python cli.py version
echo ""

# 测试分析命令
echo "4. 测试分析命令..."
python cli.py analyze tests/samples/test_firmware.bin
echo ""

# 测试字符串提取
echo "5. 测试字符串提取..."
python cli.py strings tests/samples/test_firmware.bin | head -10
echo ""

# 测试 CFG 生成
echo "6. 测试 CFG 生成..."
python cli.py cfg tests/samples/test_firmware.bin --address 0x08000100 --output tests/samples/test_cfg.dot
echo "  CFG 已保存到 tests/samples/test_cfg.dot"
echo ""

# 测试 JSON 报告
echo "7. 测试 JSON 报告..."
python cli.py analyze tests/samples/test_firmware.bin --report json --output tests/samples/test_report.json
if [ -f tests/samples/test_report.json ]; then
    echo "  ✓ JSON 报告已生成"
fi
echo ""

echo "=========================================="
echo "所有测试完成！"
echo "=========================================="
