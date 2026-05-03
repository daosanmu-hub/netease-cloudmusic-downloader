#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
网易云音乐下载器 - 启动器
=========================
自动检查环境、引导配置、启动下载
"""
import json
import os
import subprocess
import sys
import webbrowser

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
COOKIES_FILE = os.path.join(BASE_DIR, "cookies.txt")
MAIN_SCRIPT = os.path.join(BASE_DIR, "cloudmusic_download.py")
CONVERT_SCRIPT = os.path.join(BASE_DIR, "convert_cookies.py")


def print_banner():
    print("=" * 56)
    print("   网易云音乐下载器")
    print("   支持: 点赞歌曲 / 指定歌曲 / 整张专辑")
    print("=" * 56)


def check_python():
    """检查 Python 环境"""
    print("\n[1/4] 检查 Python 环境...")
    v = sys.version_info
    if v.major < 3 or (v.major == 3 and v.minor < 6):
        print(f"  [错误] Python 版本过低: {sys.version}")
        print("  请安装 Python 3.6+：https://www.python.org/downloads/")
        input("\n按 Enter 退出...")
        sys.exit(1)
    print(f"  [OK] Python {v.major}.{v.minor}.{v.micro}")


def check_config():
    """检查/生成配置文件"""
    print("\n[2/4] 检查配置文件...")
    default = {
        "cookies_file": "cookies.txt",
        "output_dir": "下载的歌曲",
        "quality": "exhigh",
        "max_count": 99999
    }

    if not os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(default, f, ensure_ascii=False, indent=2)
        print(f"  [OK] 已生成 config.json")
        print(f"  如需修改音质/保存路径，用记事本打开 config.json 即可")
        print(f"  修改后重新启动即可")
        return None

    with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
        config = json.load(f)
    for k, v in default.items():
        config.setdefault(k, v)

    print(f"  [OK] 配置文件已加载")
    mode = config.get('mode', 'liked')
    mode_names = {'liked': '点赞歌曲', 'songs': '指定歌曲', 'album': '整张专辑'}
    print(f"  当前模式: {mode_names.get(mode, mode)}")
    print(f"  保存位置: {os.path.join(BASE_DIR, config.get('output_dir', '下载的歌曲'))}")
    print(f"  音质:     {config.get('quality', 'exhigh')}")
    if mode == 'songs':
        ids = config.get('song_ids', [])
        print(f"  歌曲ID:   {ids if ids else '未填写'}")
    elif mode == 'album':
        aid = config.get('album_id', 0)
        print(f"  专辑ID:   {aid if aid else '未填写'}")
    print()
    print("  [提示] 切换下载模式:")
    print("     用记事本打开 config.json")
    print("     修改 mode 为: liked / songs / album")
    print("     对应填写 song_ids[] 或 album_id")
    return config


def check_cookies():
    """检查 cookies"""
    print("\n[3/4] 检查 Cookies...")
    cookies_path = COOKIES_FILE

    # 尝试从配置读取路径
    try:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            cfg = json.load(f)
        custom = cfg.get('cookies_file', '')
        if custom and custom != 'cookies.txt':
            custom_path = os.path.join(BASE_DIR, custom)
            if os.path.exists(custom_path):
                cookies_path = custom_path
    except:
        pass

    if not os.path.exists(cookies_path):
        print("  [提示] cookies.txt 未找到！")
        print()
        print("  ====== 请选择一种方式获取 Cookies ======")
        print()
        print("  [方法 A] 使用 EditThisCookie 扩展（推荐）")
        crx_file = os.path.join(BASE_DIR, "EditThisCookie_v3.crx")
        if os.path.exists(crx_file):
            print(f"    打开 Chrome → 地址栏输入 chrome://extensions/")
            print(f"    打开右上角「开发者模式」→ 拖入目录中的 CRX 文件")
            os.startfile(crx_file)
        else:
            webbrowser.open("https://chromewebstore.google.com/detail/editthiscookie-v3/ojfebgpkimhlhcblbalbfjblapadhbol")
            print("    已自动打开扩展安装页面")
        print("    安装后登录 music.163.com → 点扩展图标 → Export")
        print("    保存为 cookies.json 到本目录")
        print()
        print("  [方法 B] 手动从 F12 复制（无需安装任何东西）")
        print("    1. 用 Chrome/Edge 打开 https://music.163.com 并登录")
        print("    2. 按 F12 打开开发者工具")
        print("    3. 点顶部「Application」(应用) 选项卡")
        print("    4. 左侧找到 Cookies → music.163.com")
        print("    5. 点任意一个 cookie → Ctrl+A 全选 → Ctrl+C 复制")
        print("    6. 双击「从剪贴板保存cookies.bat」粘贴保存")
        print()
        print("  [方法 C] Console 提取（最简）")
        print("    1. 登录 https://music.163.com")
        print("    2. 按 F12 → Console（控制台）")
        print("    3. 粘贴下面代码后回车：")
        print('       console.log(document.cookie.split(";").join("\\n"))')
        print("    4. 全选输出 (Ctrl+A) → 复制 (Ctrl+C)")
        print("    5. 双击「从剪贴板保存cookies.bat」粘贴保存")
        print()
        print("  选择方法 A 时，按 Enter 后会自动尝试转换...")
        input("  完成后按 Enter 继续检查...")

        # 重新检查 - 自动转换找到的 JSON 文件
        if not os.path.exists(cookies_path):
            json_files = [f for f in os.listdir(BASE_DIR)
                          if f.endswith('.json') and f != 'config.json']
            if json_files:
                print(f"\n  发现 JSON 文件: {json_files[0]}，正在自动转换...")
                subprocess.run([sys.executable, CONVERT_SCRIPT, json_files[0]],
                               cwd=BASE_DIR)

            if not os.path.exists(cookies_path):
                print("  [错误] 仍未检测到 cookies.txt")
                print("  请把 JSON 文件拖到 convert_cookies.py 上转换")
                input("\n按 Enter 退出...")
                sys.exit(1)

    print("  [OK] Cookies 已就绪")


def check_mutagen():
    """检查可选依赖"""
    print("\n[4/4] 检查 MP3 标签支持...")
    try:
        import mutagen
        print("  [OK] mutagen 已安装，封面/歌词将嵌入 MP3")
    except ImportError:
        print("  [信息] mutagen 未安装（不影响下载）")
        print("        如需封面/歌词嵌入 MP3，运行: pip install mutagen")


def main():
    print_banner()
    check_python()

    config = check_config()
    if config is None:
        input("\n按 Enter 退出...")
        return

    check_cookies()
    check_mutagen()

    print("\n" + "=" * 56)
    print("  所有检查通过，准备开始下载！")
    print("=" * 56)
    print()

    # 启动主脚本
    result = subprocess.run([sys.executable, MAIN_SCRIPT], cwd=BASE_DIR)

    if result.returncode != 0:
        print(f"\n[错误] 下载脚本异常退出 (code: {result.returncode})")
    else:
        print("\n下载完成！")

    input("\n按 Enter 退出...")


def cookies_only():
    """仅执行 Cookies 检查流程"""
    print("=" * 56)
    print("   网易云音乐下载器 - Cookies 设置")
    print("=" * 56)
    check_cookies()
    input("\n按 Enter 退出...")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--cookies-only":
        cookies_only()
    else:
        main()
