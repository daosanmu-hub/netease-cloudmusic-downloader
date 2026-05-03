#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从剪贴板读取 cookies 并保存/转换
使用 Windows 自带 PowerShell 获取剪贴板内容
"""
import os
import subprocess
import sys
import json

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_FILE = os.path.join(BASE_DIR, "cookies.json")
CONVERT_SCRIPT = os.path.join(BASE_DIR, "convert_cookies.py")


def get_clipboard():
    """用 PowerShell 读取剪贴板"""
    try:
        result = subprocess.run(
            ["powershell", "-Command", "Get-Clipboard"],
            capture_output=True, text=True, encoding='utf-8', timeout=10
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    except Exception as e:
        print(f"读取剪贴板失败: {e}")
    return None


def main():
    print("=" * 56)
    print("  从剪贴板保存 Cookies")
    print("=" * 56)
    print()
    print("操作步骤：")
    print("  1. 浏览器 F12 → Application → Cookies → music.163.com")
    print("  2. 点一个 cookie → Ctrl+A 全选 → Ctrl+C 复制")
    print("  3. 准备好后按 Enter，自动从剪贴板保存")
    print()
    input("按 Enter 继续...")

    data = get_clipboard()
    if not data:
        print()
        print("[错误] 剪贴板为空！")
        print("请先按 F12 复制 cookies，再重新运行")
        input("按 Enter 退出...")
        sys.exit(1)

    # 保存为 JSON 文件
    # 尝试解析 JSON，如果是 JSON 格式就格式化保存
    try:
        parsed = json.loads(data)
        formatted = json.dumps(parsed, ensure_ascii=False, indent=2)
        with open(JSON_FILE, 'w', encoding='utf-8') as f:
            f.write(formatted)
        print(f"\n[OK] 已保存为 cookies.json（JSON 格式，{len(parsed)} 条）")
    except json.JSONDecodeError:
        # 纯文本格式
        with open(JSON_FILE, 'w', encoding='utf-8') as f:
            f.write(data)
        lines = [l for l in data.split('\n') if l.strip()]
        print(f"\n[OK] 已保存为 cookies.json（文本格式，{len(lines)} 行）")

    # 自动转换格式
    print("\n正在自动转换格式...")
    result = subprocess.run(
        [sys.executable, CONVERT_SCRIPT, JSON_FILE],
        cwd=BASE_DIR, capture_output=True, text=True
    )
    print(result.stdout.strip())

    cookies_txt = os.path.join(BASE_DIR, "cookies.txt")
    if os.path.exists(cookies_txt):
        print()
        print("[OK] 全部完成！")
        print("现在双击 run.bat 开始下载歌曲！")
    else:
        print()
        print("[错误] 转换失败，请手动运行:")
        print(f"  python convert_cookies.py cookies.json")

    input("\n按 Enter 退出...")


if __name__ == "__main__":
    main()
