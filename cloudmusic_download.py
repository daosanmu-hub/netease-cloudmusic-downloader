#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
网易云音乐下载器
=================
三种模式：
  1. liked  - 下载点赞歌曲（默认）
  2. songs  - 下载指定歌曲（在 song_ids 填歌曲ID）
  3. album  - 下载整张专辑（在 album_id 填专辑ID）

每首保存：MP3 + 封面.jpg + 歌词.lrc + 百科.txt
可选嵌入封面和歌词到MP3（需安装 mutagen）

零外部依赖（仅使用 Python 标准库）。
如需 MP3 标签嵌入: pip install mutagen
"""
import json
import os
import sys
import time
import re
import urllib.request
import urllib.error

# ─── 默认配置 ─────────────────────────────────────────────
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
DEFAULT_CONFIG = {
    "cookies_file": os.path.join(BASE_DIR, "cookies.txt"),
    "output_dir": os.path.join(BASE_DIR, "网易云音乐下载"),
    "quality": "exhigh",
    "max_count": 99999,

    # 下载模式："liked" | "songs" | "album"
    "mode": "liked",

    # 指定歌曲（mode=songs 时生效），格式：[123456, 789012]
    # 歌曲ID从网易云网页URL获取：https://music.163.com/#/song?id=123456
    "song_ids": [],

    # 专辑ID（mode=album 时生效）
    # 专辑ID从网易云网页URL获取：https://music.163.com/#/album?id=789012
    "album_id": 0
}

# ─── 可选 mutagen ───────────────────────────────────────
try:
    from mutagen.mp3 import MP3
    from mutagen.id3 import ID3, APIC, USLT
    HAS_MUTAGEN = True
except ImportError:
    HAS_MUTAGEN = False


# ─── 工具函数 ────────────────────────────────────────────

def load_config():
    """加载配置，不存在则生成默认配置"""
    if not os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(DEFAULT_CONFIG, f, ensure_ascii=False, indent=2)
        print(f"[配置] 已生成配置文件: {CONFIG_FILE}")
        print("[配置] 请修改后重新运行")
        sys.exit(0)

    with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
        config = json.load(f)

    for k, v in DEFAULT_CONFIG.items():
        config.setdefault(k, v)

    return config


def load_cookies(cookies_file):
    """加载 Netscape 格式 cookies，返回 Cookie 请求头字符串"""
    if not os.path.exists(cookies_file):
        print(f"\n[错误] Cookies 文件不存在: {cookies_file}")
        print("请先登录 music.163.com，导出 cookies 放到此路径")
        return None

    pairs = []
    with open(cookies_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split('\t')
            if len(parts) >= 7 and parts[5].strip() and parts[6].strip():
                n = urllib.request.quote(parts[5].strip())
                v = urllib.request.quote(parts[6].strip())
                pairs.append(f"{n}={v}")

    if not pairs:
        print(f"\n[错误] Cookies 文件格式错误或为空: {cookies_file}")
        return None

    return '; '.join(pairs)


def make_headers(cookie_str=None):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        "Referer": "https://music.163.com/",
    }
    if cookie_str:
        headers["Cookie"] = cookie_str
    return headers


def http_get(url, cookie_str=None, timeout=15):
    try:
        req = urllib.request.Request(url, headers=make_headers(cookie_str))
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode('utf-8'))
    except Exception as e:
        print(f"    [网络] 请求失败: {e}")
        return None


def download_file(url, filepath, cookie_str=None, timeout=60):
    try:
        req = urllib.request.Request(url, headers=make_headers(cookie_str))
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            with open(filepath, 'wb') as f:
                while True:
                    chunk = resp.read(8192)
                    if not chunk:
                        break
                    f.write(chunk)
        return True
    except:
        return False


# ─── API ──────────────────────────────────────────────────

def get_liked_song_ids(cookie_str):
    """获取点赞歌曲 ID 列表"""
    data = http_get("https://music.163.com/api/song/like/get", cookie_str)
    if data and data.get('code') == 200:
        return data.get('ids', [])
    return []


def get_song_detail(song_ids, cookie_str):
    """批量获取歌曲详情"""
    all_songs = []
    for i in range(0, len(song_ids), 50):
        batch = song_ids[i:i + 50]
        ids_str = ','.join(map(str, batch))
        data = http_get(f"https://music.163.com/api/song/detail?ids=[{ids_str}]", cookie_str)
        if data and data.get('code') == 200:
            all_songs.extend(data.get('songs', []))
        time.sleep(0.2)
    return all_songs


def get_album_detail(album_id, cookie_str):
    """获取专辑详情及所有歌曲"""
    data = http_get(f"https://music.163.com/api/album/{album_id}", cookie_str)
    if data and data.get('code') == 200:
        album_info = data.get('album', {})
        songs = data.get('songs', [])
        # 把 album 信息嵌入每首歌
        for s in songs:
            s['album'] = album_info
            s['artists'] = album_info.get('artists', [])
        return {
            'album_name': album_info.get('name', ''),
            'album_cover': album_info.get('picUrl', ''),
            'songs': songs
        }
    return None


def get_song_url(song_id, cookie_str, quality="exhigh"):
    """获取歌曲下载地址"""
    br_map = {"standard": 128000, "higher": 192000, "exhigh": 320000, "lossless": 999000}
    br = br_map.get(quality, 320000)
    data = http_get(f"https://music.163.com/api/song/enhance/player/url?ids=[{song_id}]&br={br}", cookie_str)
    if data and data.get('code') == 200:
        d = data.get('data', [{}])[0]
        return {'url': d.get('url'), 'br': d.get('br', 0), 'size': d.get('size', 0)}
    return None


def get_lyric(song_id, cookie_str):
    """获取歌词"""
    data = http_get(f"https://music.163.com/api/song/lyric?id={song_id}&lv=1&kv=1&tv=-1", cookie_str)
    if data and data.get('code') == 200:
        return data.get('lrc', {}).get('lyric', '')
    return None


def get_song_wiki(song_id, cookie_str):
    """获取歌曲百科信息"""
    data = http_get(f"https://music.163.com/api/song/detail?ids=[{song_id}]", cookie_str)
    info = {}
    if data and data.get('code') == 200:
        songs = data.get('songs', [])
        if songs:
            s = songs[0]
            info['name'] = s.get('name', '')
            info['id'] = song_id
            info['artists'] = ', '.join(a.get('name', '') for a in (s.get('artists') or []))
            album = s.get('album') or {}
            info['album'] = album.get('name', '')
            info['publish_time'] = album.get('publishTime', 0)
            info['duration'] = s.get('duration', 0)
    return info


def format_wiki_text(info):
    lines = [
        "=" * 50, "歌曲百科", "=" * 50, "",
        f"歌曲: {info.get('name', '未知')}",
        f"歌手: {info.get('artists', '未知')}",
        f"专辑: {info.get('album', '未知')}",
    ]
    if info.get('publish_time'):
        t = time.strftime('%Y-%m-%d', time.localtime(info['publish_time'] / 1000))
        lines.append(f"发行时间: {t}")
    if info.get('duration'):
        d = info['duration'] // 1000
        lines.append(f"时长: {d // 60}:{d % 60:02d}")
    lines += [f"歌曲ID: {info.get('id', '')}", "", "=" * 50, "来源: 网易云音乐", "=" * 50]
    return '\n'.join(lines)


def sanitize_filename(name):
    name = re.sub(r'[<>:"/\\|?*]', '', name)
    name = name.replace('\xa0', ' ').strip()
    return name[:80] or "未知歌曲"


# ─── MP3 元数据嵌入 ──────────────────────────────────────

def embed_metadata(mp3_path, cover_path=None, lrc_path=None):
    if not HAS_MUTAGEN:
        return False
    try:
        audio = MP3(mp3_path, ID3=ID3)
        if audio.tags is None:
            audio.add_tags()
        if cover_path and os.path.exists(cover_path):
            with open(cover_path, 'rb') as f:
                audio.tags.add(APIC(encoding=3, mime='image/jpeg', type=3, desc='Cover', data=f.read()))
        if lrc_path and os.path.exists(lrc_path):
            with open(lrc_path, 'r', encoding='utf-8') as f:
                audio.tags.add(USLT(encoding=3, lang='chi', desc='Lyrics', text=f.read()))
        audio.save()
        return True
    except:
        return False


# ─── 下载 ─────────────────────────────────────────────────

def download_song(song, cookie_str, output_dir, quality="exhigh"):
    """下载一首歌曲的全部内容"""
    song_id = song.get('id')
    song_name = song.get('name', 'Unknown').replace('\xa0', ' ')

    artists_list = song.get('artists') or song.get('ar') or []
    artists = ', '.join(a.get('name', '').replace('\xa0', ' ') for a in artists_list if a.get('name'))
    if not artists:
        artists = (song.get('album') or song.get('al') or {}).get('name', 'Unknown')

    album = song.get('album') or song.get('al') or {}
    cover_url = album.get('picUrl', '')

    base = sanitize_filename(f"{artists} - {song_name}")
    mp3_path = os.path.join(output_dir, f"{base}.mp3")
    cover_path = os.path.join(output_dir, f"{base}.jpg")
    lrc_path = os.path.join(output_dir, f"{base}.lrc")
    wiki_path = os.path.join(output_dir, f"{base}_百科.txt")

    if os.path.exists(mp3_path):
        return {'status': 'skipped', 'reason': '已存在'}

    # 获取下载链接
    url_info = get_song_url(song_id, cookie_str, quality)
    if not url_info or not url_info.get('url'):
        url_info = get_song_url(song_id, cookie_str, "standard")
        if not url_info or not url_info.get('url'):
            return {'status': 'failed', 'reason': '无法获取下载链接（可能受版权保护）'}

    # 下载 MP3
    if not download_file(url_info['url'], mp3_path, cookie_str):
        return {'status': 'failed', 'reason': 'MP3 下载失败'}

    # 下载封面
    if cover_url:
        download_file(cover_url, cover_path)

    # 歌词
    lyric = get_lyric(song_id, cookie_str)
    if lyric:
        try:
            with open(lrc_path, 'w', encoding='utf-8') as f:
                f.write(lyric)
        except:
            pass

    # 百科
    wiki = get_song_wiki(song_id, cookie_str)
    if wiki:
        try:
            with open(wiki_path, 'w', encoding='utf-8') as f:
                f.write(format_wiki_text(wiki))
        except:
            pass

    embed_metadata(mp3_path, cover_path, lrc_path)

    br_kbps = url_info.get('br', 0) // 1000
    return {'status': 'success', 'quality': f"{br_kbps}kbps", 'size': url_info.get('size', 0)}


def download_songs(songs, cookie_str, output_dir, quality):
    """批量下载歌曲"""
    print(f"\n开始下载 {len(songs)} 首歌曲...")
    print("-" * 60)

    stats = {'success': 0, 'failed': 0, 'skipped': 0}
    for i, song in enumerate(songs, 1):
        song_name = song.get('name', 'Unknown').replace('\xa0', ' ')
        artists_list = song.get('artists') or song.get('ar') or []
        artists = ', '.join(a.get('name', '') for a in artists_list if a.get('name'))
        print(f"\n[{i}/{len(songs)}] {artists} - {song_name}")

        result = download_song(song, cookie_str, output_dir, quality)

        if result['status'] == 'success':
            print(f"    [OK] {result['quality']}")
            stats['success'] += 1
        elif result['status'] == 'skipped':
            print(f"    [跳过] 已存在")
            stats['skipped'] += 1
        else:
            print(f"    [失败] {result['reason']}")
            stats['failed'] += 1

        time.sleep(0.5)

    return stats


# ─── 各模式 ──────────────────────────────────────────────

def mode_liked(cookie_str, config):
    """模式：下载点赞歌曲"""
    output_dir = config['output_dir']
    quality = config['quality']
    max_count = config['max_count']

    print("\n[1/3] 获取点赞歌曲列表...")
    song_ids = get_liked_song_ids(cookie_str)
    if not song_ids:
        print("  [结果] 未获取到点赞歌曲")
        print("  可能原因: cookies 过期 / 未登录 / 没有点赞歌曲")
        return
    print(f"  [结果] 共 {len(song_ids)} 首点赞歌曲")

    print("\n[2/3] 获取歌曲详情...")
    songs = get_song_detail(song_ids[:max_count], cookie_str)
    print(f"  [结果] 获取到 {len(songs)} 首歌曲信息")

    stats = download_songs(songs, cookie_str, output_dir, quality)

    print("\n" + "=" * 60)
    print(f"  下载完成!")
    print(f"  成功: {stats['success']}  |  跳过: {stats['skipped']}  |  失败: {stats['failed']}")
    print(f"  保存位置: {output_dir}")
    print("=" * 60)


def mode_songs(cookie_str, config):
    """模式：下载指定歌曲"""
    output_dir = config['output_dir']
    quality = config['quality']
    song_ids = config.get('song_ids', [])

    if not song_ids:
        print("\n[错误] 未填写歌曲 ID")
        print("请在 config.json 中填写 song_ids，例如：")
        print('  "song_ids": [123456, 789012]')
        print("歌曲ID从网页URL获取：https://music.163.com/#/song?id=123456")
        return

    print(f"\n获取 {len(song_ids)} 首歌曲信息...")
    songs = get_song_detail(song_ids, cookie_str)
    if not songs:
        print("  [失败] 未找到歌曲，请检查 ID 是否正确")
        return
    print(f"  [结果] 找到 {len(songs)} 首歌曲")

    stats = download_songs(songs, cookie_str, output_dir, quality)

    print("\n" + "=" * 60)
    print(f"  下载完成!")
    print(f"  成功: {stats['success']}  |  跳过: {stats['skipped']}  |  失败: {stats['failed']}")
    print(f"  保存位置: {output_dir}")
    print("=" * 60)


def mode_album(cookie_str, config):
    """模式：下载整张专辑"""
    output_dir = config['output_dir']
    quality = config['quality']
    album_id = config.get('album_id', 0)

    if not album_id:
        print("\n[错误] 未填写专辑 ID")
        print("请在 config.json 中填写 album_id，例如：")
        print('  "album_id": 789012')
        print("专辑ID从网页URL获取：https://music.163.com/#/album?id=789012")
        return

    print(f"\n获取专辑信息 (ID: {album_id})...")
    album_data = get_album_detail(album_id, cookie_str)
    if not album_data:
        print("  [失败] 未找到专辑，请检查 ID 是否正确")
        return

    songs = album_data['songs']
    album_name = album_data.get('album_name', f"专辑_{album_id}")
    album_dir = sanitize_filename(album_name)

    # 专辑歌曲放到单独文件夹
    if not os.path.isabs(output_dir) or os.path.basename(output_dir) != album_dir:
        output_dir = os.path.join(output_dir, album_dir)

    print(f"  专辑: {album_name}")
    print(f"  歌曲: {len(songs)} 首")
    print(f"  保存: {output_dir}")

    os.makedirs(output_dir, exist_ok=True)

    stats = download_songs(songs, cookie_str, output_dir, quality)

    print("\n" + "=" * 60)
    print(f"  专辑下载完成!")
    print(f"  成功: {stats['success']}  |  跳过: {stats['skipped']}  |  失败: {stats['failed']}")
    print(f"  保存位置: {output_dir}")
    print("=" * 60)


# ─── 主入口 ──────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  网易云音乐下载器")
    print("=" * 60)

    config = load_config()

    # 路径处理
    cookies_file = config['cookies_file']
    if not os.path.isabs(cookies_file):
        cookies_file = os.path.join(BASE_DIR, cookies_file)

    output_dir = config['output_dir']
    if not os.path.isabs(output_dir):
        output_dir = os.path.join(BASE_DIR, output_dir)

    quality = config['quality']
    mode = config.get('mode', 'liked')

    # 模式名称映射
    mode_names = {'liked': '点赞歌曲', 'songs': '指定歌曲', 'album': '整张专辑'}
    print(f"  模式:      {mode_names.get(mode, mode)}")
    print(f"  音质:      {quality}")
    print(f"  保存位置:  {output_dir}")
    if HAS_MUTAGEN:
        print(f"  MP3嵌入:   已启用")
    else:
        print(f"  MP3嵌入:   未启用 (pip install mutagen)")
    print("-" * 60)

    # 加载 cookies
    cookie_str = load_cookies(cookies_file)
    if not cookie_str:
        return

    os.makedirs(output_dir, exist_ok=True)

    # 根据模式分发
    if mode == 'liked':
        mode_liked(cookie_str, config)
    elif mode == 'songs':
        mode_songs(cookie_str, config)
    elif mode == 'album':
        mode_album(cookie_str, config)
    else:
        print(f"\n[错误] 未知模式: {mode}")
        print('支持的模式: "liked", "songs", "album"')

    input("\n按 Enter 键退出...")


if __name__ == "__main__":
    main()
