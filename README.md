# 网易云音乐下载器

> 零依赖、纯 Python 标准库实现的网易云音乐下载工具，支持图形界面和命令行两种模式。

![Python](https://img.shields.io/badge/Python-3.6+-blue)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey)
![License](https://img.shields.io/badge/License-MIT-green)

---

## 功能

- **点赞歌曲下载** — 一键下载你所有喜欢的歌曲
- **指定歌曲下载** — 按歌曲 ID 精确下载
- **专辑下载** — 输入专辑 ID 下载整张专辑（自动创建专辑文件夹）
- **多种音质** — 支持 标准(128k) / 较高(192k) / 极高(320k)
- **MP3 标签嵌入** — 可选安装 mutagen 自动嵌入封面和歌词
- **图形界面** — 基于 tkinter 的现代风格 GUI
- **零外部依赖** — 仅使用 Python 标准库，开箱即用

## 快速开始

### 方法一：图形界面（推荐）

```bash
python gui.py
```

或双击 `run.bat`。

### 方法二：命令行模式

```bash
python launcher.py
```

或双击 `命令行模式.bat`。

### 方法三：编译版 EXE

在 [Releases](https://github.com/daosanmu-hub/netease-cloudmusic-downloader/releases) 页面下载预编译的 `网易云音乐下载器.exe`，直接双击运行。

## 首次使用

### 获取 Cookies

本工具需要登录态的 Cookies 才能下载歌曲：

**方法 A（推荐）：F12 Application 复制**
1. 用 Chrome/Edge 打开 [music.163.com](https://music.163.com) 并登录
2. 按 `F12` → `Application` 选项卡
3. 左侧 `Cookies → music.163.com`
4. 点任意记录 → `Ctrl+A` 全选 → `Ctrl+C` 复制
5. 在 GUI 中点「从剪贴板导出」自动转换

**方法 B：Console 提取**
1. 登录 [music.163.com](https://music.163.com)
2. 按 `F12` → `Console` 选项卡
3. 粘贴以下代码后回车：
   ```javascript
   console.log(document.cookie.split(";").join("\n"))
   ```
4. 全选输出 → 复制 → 在 GUI 中点「从剪贴板导出」

**方法 C：EditThisCookie 扩展**
1. 安装 EditThisCookie 扩展
2. 登录 [music.163.com](https://music.163.com)
3. 点扩展图标 → Export → 保存为 cookies.json
4. 双击 `获取Cookies.bat` 自动转换

## 配置文件 `config.json`

```json
{
  "cookies_file": "cookies.txt",
  "output_dir": "网易云音乐下载",
  "quality": "exhigh",
  "max_count": 99999,
  "mode": "liked",
  "song_ids": [],
  "album_id": 0
}
```

| 参数 | 说明 | 可选值 |
|------|------|--------|
| `mode` | 下载模式 | `liked` / `songs` / `album` |
| `quality` | 音质 | `standard` / `higher` / `exhigh` |
| `max_count` | 最大下载数量 | 数字 |
| `song_ids` | 指定歌曲 ID 列表 | `[id1, id2, ...]` |
| `album_id` | 专辑 ID | 数字 |

## MP3 标签支持（可选）

如需自动嵌入封面图片和歌词到 MP3 文件：

```bash
pip install mutagen
```

未安装不影响下载功能。

## 项目文件说明

| 文件 | 说明 |
|------|------|
| `gui.py` | 图形界面主程序 |
| `cloudmusic_download.py` | 下载核心引擎 |
| `launcher.py` | 命令行启动器 |
| `convert_cookies.py` | Cookie 格式转换 |
| `save_clipboard.py` | 剪贴板读取工具 |
| `config.json` | 用户配置文件 |
| `run.bat` | 启动 GUI 的批处理 |
| `EditThisCookie_v3.crx` | Chrome 扩展备份 |

## 技术特点

- **零外部依赖** — 仅使用 `urllib`、`tkinter`、`json` 等 Python 标准库
- **Cookie 格式兼容** — 自动识别和转换 EditThisCookie JSON / F12 复制文本 / Console 输出
- **线程安全** — GUI 下载操作在后台线程执行，不阻塞界面
- **信号源质量** — 使用网易云官方 API，非第三方解析

## 致谢

本程序由 **深度求索 DeepSeek-V4-Pro** 辅助开发。

## 免责声明

- 本工具仅供学习研究使用，请勿用于商业用途
- 下载的音乐文件版权归网易云音乐所有
- 请遵守相关法律法规，下载后于 24 小时内删除

## License

MIT
