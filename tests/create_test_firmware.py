#!/usr/bin/env python3
"""
创建测试用 STM32 固件样本
"""

import struct
import os


def create_test_bin():
    """创建简单的 Binary 格式测试固件"""
    # STM32F1 典型向量表结构
    data = bytearray()

    # Word 0: Initial Stack Pointer (RAM at 0x20000000)
    data.extend(struct.pack('<I', 0x20001000))

    # Word 1: Reset Handler (Flash at 0x08000100)
    data.extend(struct.pack('<I', 0x08000100))

    # 填充到 0x100
    while len(data) < 0x100:
        data.extend(struct.pack('<I', 0xFFFFFFFF))

    # 添加一些模拟代码（Thumb 指令）
    # 0x08000100: push {r4, r5, lr}
    data.extend(bytes([0x2D, 0xE9, 0x10, 0x48]))
    # 0x08000104: sub sp, #16
    data.extend(bytes([0x04, 0xB0]))
    # 0x08000106: mov r0, #0
    data.extend(bytes([0x00, 0x20]))
    # 0x08000108: movs r1, #0
    data.extend(bytes([0x01, 0x21]))
    # 0x0800010A: str r0, [sp, #12]
    data.extend(bytes([0x03, 0x60]))
    # 0x0800010C: bl 0x08000120
    data.extend(bytes([0x09, 0xF0, 0x09, 0xF8]))
    # 0x08000110: pop {r4, r5, pc}
    data.extend(bytes([0xBD, 0xE8, 0x10, 0x88]))

    # 填充到 0x120
    while len(data) < 0x120:
        data.extend(struct.pack('<I', 0xFFFFFFFF))

    # 子函数
    # 0x08000120: push {r4, lr}
    data.extend(bytes([0x80, 0xB5]))
    # 0x08000122: movs r4, #0
    data.extend(bytes([0x04, 0x24]))
    # 0x08000124: movs r0, r4
    data.extend(bytes([0x20, 0x46]))
    # 0x08000126: adds r4, #1
    data.extend(bytes([0x01, 0x34]))
    # 0x08000128: cmp r4, #10
    data.extend(bytes([0x0A, 0x2C]))
    # 0x0800012A: blt 0x08000124
    data.extend(bytes([0xFB, 0xD5]))
    # 0x0800012C: pop {r4, pc}
    data.extend(bytes([0x80, 0xBD]))

    # 添加一些字符串
    strings = [
        b"STM32 Test Firmware v1.0",
        b"UART initialized at 115200 baud",
        b"SPI1 ready",
        b"I2C1 scanning...",
        b"Error: Timeout",
        b"HAL_Init",
    ]

    string_offset = 0x200
    for s in strings:
        data.extend(s)
        data.extend(b'\x00')

    # 确保文件大小合理
    while len(data) < 0x1000:
        data.extend(struct.pack('<I', 0xFFFFFFFF))

    return bytes(data)


def create_test_hex(data):
    """创建 Intel Hex 格式测试固件"""
    hex_lines = []

    # 转换为 Intel Hex 格式
    for offset in range(0, len(data), 16):
        chunk = data[offset:offset+16]
        record_length = len(chunk)
        address = 0x08000000 + offset
        record_type = 0x00  # Data

        # Calculate checksum
        checksum = (record_length + (address >> 8) + (address & 0xFF) + record_type + sum(chunk)) & 0xFF
        checksum = (0x100 - checksum) & 0xFF

        # Format line
        hex_line = f":{record_length:02X}{address:04X}{record_type:02X}{chunk.hex():>32s}{checksum:02X}"
        hex_lines.append(hex_line)

    # Add EOF record
    hex_lines.append(":00000001FF")

    return '\n'.join(hex_lines)


def main():
    """创建测试固件文件"""
    samples_dir = os.path.join(os.path.dirname(__file__), 'samples')
    os.makedirs(samples_dir, exist_ok=True)

    # 创建 Binary 格式
    bin_data = create_test_bin()
    bin_path = os.path.join(samples_dir, 'test_firmware.bin')
    with open(bin_path, 'wb') as f:
        f.write(bin_data)
    print(f"创建: {bin_path}")

    # 创建 Intel Hex 格式
    hex_data = create_test_hex(bin_data)
    hex_path = os.path.join(samples_dir, 'test_firmware.hex')
    with open(hex_path, 'w') as f:
        f.write(hex_data)
    print(f"创建: {hex_path}")

    print("\n测试固件已创建！")
    print(f"固件大小: {len(bin_data)} bytes")
    print(f"字符串数量: 6")
    print(f"函数数量: 2")


if __name__ == '__main__':
    main()
