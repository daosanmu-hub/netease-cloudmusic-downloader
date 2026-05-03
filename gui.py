#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
网易云音乐下载器 - 桌面 GUI 版
==============================
现代风格界面，使用 tkinter 自定义主题
"""
import json
import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog

# ─── 导入核心模块 ────────────────────────────────────────
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

import cloudmusic_download as core
from save_clipboard import get_clipboard

CONFIG_FILE = os.path.join(BASE_DIR, "config.json")

# ─── 配色方案 ────────────────────────────────────────────
COLORS = {
    'bg': '#f0f2f5',
    'card': '#ffffff',
    'card_border': '#e0e0e0',
    'accent': '#C20C0C',       # 网易云红
    'accent_hover': '#a00a0a',
    'accent_light': '#fce8e8',
    'text': '#1a1a1a',
    'text_secondary': '#666666',
    'text_muted': '#999999',
    'success': '#52c41a',
    'warning': '#faad14',
    'tab_bg': '#ffffff',
    'input_bg': '#fafafa',
    'log_bg': '#1e1e1e',
    'log_fg': '#d4d4d4',
    'header_bg': '#C20C0C',
    'header_fg': '#ffffff',
    'divider': '#e8e8e8',
    'hover_bg': '#f5f5f5',
}


# ═══════════════════════════════════════════════════════════
#  主应用
# ═══════════════════════════════════════════════════════════

class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("网易云音乐下载器")
        self.root.geometry("780x720")
        self.root.minsize(680, 620)
        self.root.configure(bg=COLORS['bg'])

        # 加载配置
        self.config = self._load_config()

        # 初始化样式
        self._setup_styles()

        self._build_ui()
        self._update_config_display()

    # ─── 样式系统 ─────────────────────────────────────────

    def _setup_styles(self):
        """配置 ttk 主题样式（clam 主题确保所有颜色生效）"""
        style = ttk.Style()
        # 强制使用 clam 主题，该主题在 Windows 上完全支持背景/前景色
        style.theme_use('clam')
        # 某些系统上 clam 可能不可用，fallback
        if 'clam' not in style.theme_names():
            available = style.theme_names()
            for t in ['vista', 'xpnative', 'winnative', 'default']:
                if t in available:
                    style.theme_use(t)
                    break

        # 全局默认
        style.configure('.', font=('微软雅黑', 10), background=COLORS['bg'])
        style.configure('TFrame', background=COLORS['bg'])
        style.configure('Card.TFrame', background=COLORS['card'])
        style.configure('TLabel', background=COLORS['bg'], foreground=COLORS['text'])
        style.configure('Card.TLabel', background=COLORS['card'], foreground=COLORS['text'])
        style.configure('Header.TLabel',
                         font=('微软雅黑', 18, 'bold'),
                         background=COLORS['header_bg'],
                         foreground=COLORS['header_fg'],
                         padding=10)
        style.configure('Subtitle.TLabel',
                         font=('微软雅黑', 9),
                         foreground=COLORS['text_secondary'],
                         background=COLORS['card'])
        style.configure('Bold.TLabel',
                         font=('微软雅黑', 10, 'bold'),
                         background=COLORS['card'],
                         foreground=COLORS['text'])
        style.configure('Status.TLabel',
                         font=('微软雅黑', 9),
                         foreground=COLORS['text_muted'],
                         background=COLORS['bg'])

        # 普通按钮
        style.configure('TButton',
                         font=('微软雅黑', 10),
                         padding=(12, 6))
        # 主按钮（红色）
        style.configure('Primary.TButton',
                         font=('微软雅黑', 10, 'bold'),
                         padding=(20, 8),
                         background=COLORS['accent'],
                         foreground='white',
                         borderwidth=0,
                         focusthickness=0)
        style.map('Primary.TButton',
                   background=[('active', COLORS['accent_hover']),
                               ('pressed', COLORS['accent_hover']),
                               ('disabled', '#cccccc')],
                   foreground=[('disabled', '#999999')])
        # 小按钮
        style.configure('Small.TButton',
                         font=('微软雅黑', 9),
                         padding=(8, 4))

        # 标签页
        style.configure('TNotebook', background=COLORS['bg'], borderwidth=0)
        style.configure('TNotebook.Tab',
                         font=('微软雅黑', 10, 'bold'),
                         padding=(16, 6),
                         background=COLORS['tab_bg'],
                         foreground=COLORS['text'])
        style.map('TNotebook.Tab',
                   background=[('selected', COLORS['card']),
                               ('active', COLORS['hover_bg'])],
                   foreground=[('selected', COLORS['accent'])])

        # LabelFrame
        style.configure('TLabelframe',
                         background=COLORS['card'],
                         foreground=COLORS['text'],
                         font=('微软雅黑', 10, 'bold'),
                         borderwidth=1,
                         relief='solid')
        style.configure('TLabelframe.Label',
                         font=('微软雅黑', 10, 'bold'),
                         foreground=COLORS['accent'],
                         background=COLORS['card'])

        # Entry
        style.configure('TEntry',
                         font=('Consolas', 10),
                         fieldbackground=COLORS['input_bg'],
                         padding=4)
        style.configure('Search.TEntry',
                         font=('Consolas', 10),
                         fieldbackground=COLORS['card'])

        # Combobox
        style.configure('TCombobox',
                         font=('微软雅黑', 10),
                         fieldbackground=COLORS['input_bg'],
                         padding=4)

        # 进度条
        style.configure('TProgressbar',
                         background=COLORS['accent'],
                         troughcolor=COLORS['bg'],
                         borderwidth=0,
                         thickness=6)

        # Separator
        style.configure('TSeparator', background=COLORS['divider'])

    def _make_button(self, parent, text, command, small=False):
        """创建一个自定义样式按钮（Frame+Label，所有平台可靠渲染）"""
        btn = tk.Frame(parent, bg=COLORS['accent'],
                       cursor='hand2', bd=1, relief='raised', highlightthickness=0)
        padx, pady = (16, 6) if not small else (10, 3)

        # 先放一个占位 Label 让 Frame 有高度
        tk.Label(btn, text=text,
                 font=('微软雅黑', 11, 'bold') if not small else ('微软雅黑', 9),
                 bg=COLORS['accent'], fg='white',
                 padx=padx, pady=pady).pack()

        def _click(e):
            if getattr(btn, '_enabled', True):
                for child in btn.winfo_children():
                    child.configure(bg=COLORS['accent_hover'])
                btn.configure(bg=COLORS['accent_hover'])
                command()

        def _enter(e):
            if getattr(btn, '_enabled', True):
                for child in btn.winfo_children():
                    child.configure(bg=COLORS['accent_hover'])
                btn.configure(bg=COLORS['accent_hover'])

        def _leave(e):
            if getattr(btn, '_enabled', True):
                for child in btn.winfo_children():
                    child.configure(bg=COLORS['accent'])
                btn.configure(bg=COLORS['accent'])

        btn.bind("<Button-1>", _click)
        btn.bind("<Enter>", _enter)
        btn.bind("<Leave>", _leave)
        for child in btn.winfo_children():
            child.bind("<Button-1>", _click)
            child.bind("<Enter>", _enter)
            child.bind("<Leave>", _leave)

        def _disable():
            btn._enabled = False
            btn.configure(bg='#cccccc', cursor='arrow')
            for child in btn.winfo_children():
                child.configure(bg='#cccccc', fg='#999999')

        def _enable():
            btn._enabled = True
            btn.configure(bg=COLORS['accent'], cursor='hand2')
            for child in btn.winfo_children():
                child.configure(bg=COLORS['accent'], fg='white')

        btn.disable = _disable
        btn.enable = _enable
        btn.set_text = lambda t: btn.winfo_children()[0].configure(text=t) if btn.winfo_children() else None

        return btn

    # ─── UI 构建 ──────────────────────────────────────────

    def _build_ui(self):
        # 主容器（圆角效果通过 padding 和背景色模拟）
        outer = tk.Frame(self.root, bg=COLORS['bg'])
        outer.pack(fill=tk.BOTH, expand=True)

        # ── 顶部：标题栏 ──
        header_frame = tk.Frame(outer, bg=COLORS['header_bg'], height=56)
        header_frame.pack(fill=tk.X, side=tk.TOP)
        header_frame.pack_propagate(False)

        tk.Label(header_frame,
                 text="♫ 网易云音乐下载器",
                 font=('微软雅黑', 18, 'bold'),
                 bg=COLORS['header_bg'],
                 fg=COLORS['header_fg']).pack(side=tk.LEFT, padx=20, pady=10)

        tk.Label(header_frame,
                 text="v2.0 · 零依赖",
                 font=('微软雅黑', 9),
                 bg=COLORS['header_bg'],
                 fg='#ffcccc').pack(side=tk.RIGHT, padx=20, pady=10)

        # ── 主体区域 ──
        body = tk.Frame(outer, bg=COLORS['bg'])
        body.pack(fill=tk.BOTH, expand=True, padx=12, pady=(8, 4))

        # ── Notebook 标签页 ──
        notebook_frame = tk.Frame(body, bg=COLORS['bg'])
        notebook_frame.pack(fill=tk.BOTH, expand=True)

        self.notebook = ttk.Notebook(notebook_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self.tab_liked = ttk.Frame(self.notebook, style='Card.TFrame', padding=0)
        self.tab_songs = ttk.Frame(self.notebook, style='Card.TFrame', padding=0)
        self.tab_album = ttk.Frame(self.notebook, style='Card.TFrame', padding=0)
        self.tab_cookies = ttk.Frame(self.notebook, style='Card.TFrame', padding=0)

        self.notebook.add(self.tab_liked, text="  点赞歌曲  ")
        self.notebook.add(self.tab_songs, text="  指定歌曲  ")
        self.notebook.add(self.tab_album, text="  专辑下载  ")
        self.notebook.add(self.tab_cookies, text="  🍪 Cookies教程  ")

        # 在 tab 内部建一个带 padding 的容器
        self._build_tab_liked()
        self._build_tab_songs()
        self._build_tab_album()
        self._build_tab_cookies()

        # ── 底部：进度条 ──
        progress_frame = tk.Frame(body, bg=COLORS['bg'])
        progress_frame.pack(fill=tk.X, pady=(2, 0))

        self.progress = ttk.Progressbar(progress_frame, mode='indeterminate', length=200)
        self.progress.pack(side=tk.RIGHT, padx=(5, 0))
        self.status_var = tk.StringVar(value="就绪")
        status_label = ttk.Label(progress_frame, textvariable=self.status_var,
                                 style='Status.TLabel')
        status_label.pack(side=tk.LEFT, padx=(0, 5))
        self.progress_label = ttk.Label(progress_frame, text='', style='Status.TLabel')
        self.progress_label.pack(side=tk.RIGHT)

        # ── 底部：日志区 ──
        log_outer = tk.Frame(body, bg=COLORS['bg'])
        log_outer.pack(fill=tk.BOTH, pady=(4, 0), expand=False)

        log_header = tk.Frame(log_outer, bg=COLORS['bg'])
        log_header.pack(fill=tk.X)
        tk.Label(log_header,
                 text="📋 运行日志",
                 font=('微软雅黑', 9, 'bold'),
                 bg=COLORS['bg'],
                 fg=COLORS['text_secondary']).pack(side=tk.LEFT)

        self.log_text = scrolledtext.ScrolledText(
            log_outer, height=5,
            font=('Consolas', 9),
            bg=COLORS['log_bg'],
            fg=COLORS['log_fg'],
            insertbackground=COLORS['log_fg'],
            relief='flat', borderwidth=0,
            padx=8, pady=6,
            wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

        # 日志区边框
        log_frame_border = tk.Frame(log_outer, bg=COLORS['card_border'], height=1)
        log_frame_border.pack(fill=tk.X, pady=(0, 0))

        # ── 最底部：按钮栏 ──
        btn_bar = tk.Frame(body, bg=COLORS['bg'])
        btn_bar.pack(fill=tk.X, pady=(6, 0))

        # 左侧工具按钮
        left_btns = tk.Frame(btn_bar, bg=COLORS['bg'])
        left_btns.pack(side=tk.LEFT)

        for btn_def in [
            ("📤 导出 Cookies", self._export_cookies, 'Small.TButton'),
            ("⚙ 打开配置", self._open_config, 'Small.TButton'),
            ("📂 打开目录", self._open_output_dir, 'Small.TButton'),
        ]:
            ttk.Button(left_btns, text=btn_def[0],
                       command=btn_def[1], style=btn_def[2]).pack(side=tk.LEFT, padx=2)

        # 右侧下载按钮
        right_btns = tk.Frame(btn_bar, bg=COLORS['bg'])
        right_btns.pack(side=tk.RIGHT)

        # 最简按钮，使用默认字体确保绝对能显示
        self.download_btn = tk.Button(
            right_btns,
            text="  ▶ 开始下载  ",
            bg='#C20C0C', fg='white',
            relief='raised', bd=2,
            padx=20, pady=6,
            command=self._start_download)
        self.download_btn.pack(side=tk.RIGHT, padx=2)

        # 同时放一个文字标记辅助定位
        tk.Label(right_btns, text="[按钮区]", bg=COLORS['bg'],
                 fg='red', font=('TkDefaultFont', 8)).pack(side=tk.RIGHT, padx=4)

        # 绑定事件
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_change)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── 标签页: 点赞歌曲 ──────────────────────────────────

    def _build_tab_liked(self):
        container = tk.Frame(self.tab_liked, bg=COLORS['card'])
        container.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)

        # 说明卡片
        info_card = tk.Frame(container, bg=COLORS['accent_light'],
                             highlightbackground=COLORS['accent'],
                             highlightthickness=1, padx=12, pady=10)
        info_card.pack(fill=tk.X, pady=(0, 12))
        tk.Label(info_card,
                 text="💡 下载你所有点赞/喜欢的歌曲。需要先在浏览器登录网易云音乐并导出 Cookies。",
                 font=('微软雅黑', 9),
                 bg=COLORS['accent_light'],
                 fg=COLORS['text'], wraplength=600, justify=tk.LEFT).pack(anchor=tk.W)

        # 配置卡片
        cfg_card = tk.LabelFrame(container, text=" 下载设置 ", font=('微软雅黑', 10, 'bold'),
                                  bg=COLORS['card'], fg=COLORS['accent'],
                                  padx=14, pady=12,
                                  highlightbackground=COLORS['card_border'],
                                  highlightthickness=1)
        cfg_card.pack(fill=tk.X, pady=5)

        # 保存目录
        row_f1 = tk.Frame(cfg_card, bg=COLORS['card'])
        row_f1.pack(fill=tk.X, pady=4)
        tk.Label(row_f1, text="📁 保存目录", font=('微软雅黑', 10),
                 bg=COLORS['card'], fg=COLORS['text'], width=9, anchor=tk.W).pack(side=tk.LEFT)
        self.liked_dir_var = tk.StringVar()
        tk.Entry(row_f1, textvariable=self.liked_dir_var,
                 font=('Consolas', 10),
                 bg=COLORS['input_bg'], fg=COLORS['text'],
                 relief='solid', bd=1, width=45).pack(side=tk.LEFT, padx=8, fill=tk.X, expand=True)
        ttk.Button(row_f1, text="浏览...",
                   command=lambda: self._browse_dir(self.liked_dir_var),
                   style='Small.TButton').pack(side=tk.RIGHT)

        # 音质+数量
        row_f2 = tk.Frame(cfg_card, bg=COLORS['card'])
        row_f2.pack(fill=tk.X, pady=4)

        tk.Label(row_f2, text="🎵 音质", font=('微软雅黑', 10),
                 bg=COLORS['card'], fg=COLORS['text'], width=9, anchor=tk.W).pack(side=tk.LEFT)
        self.liked_quality_var = tk.StringVar(value="exhigh")
        q_menu = ttk.Combobox(row_f2, textvariable=self.liked_quality_var,
                              values=["exhigh (320k)", "higher (192k)", "standard (128k)"],
                              state="readonly", width=18)
        q_menu.pack(side=tk.LEFT, padx=8)

        sep = tk.Frame(row_f2, bg=COLORS['divider'], width=1, height=20)
        sep.pack(side=tk.LEFT, padx=12)

        tk.Label(row_f2, text="🔢 最大下载", font=('微软雅黑', 10),
                 bg=COLORS['card'], fg=COLORS['text']).pack(side=tk.LEFT)
        self.liked_count_var = tk.StringVar(value="99999")
        tk.Entry(row_f2, textvariable=self.liked_count_var,
                 font=('Consolas', 10),
                 bg=COLORS['input_bg'], fg=COLORS['text'],
                 relief='solid', bd=1, width=10).pack(side=tk.LEFT, padx=6)
        tk.Label(row_f2, text="首", font=('微软雅黑', 10),
                 bg=COLORS['card'], fg=COLORS['text_secondary']).pack(side=tk.LEFT)

    # ── 标签页: 指定歌曲 ──────────────────────────────────

    def _build_tab_songs(self):
        container = tk.Frame(self.tab_songs, bg=COLORS['card'])
        container.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)

        info_card = tk.Frame(container, bg=COLORS['accent_light'],
                             highlightbackground=COLORS['accent'],
                             highlightthickness=1, padx=12, pady=10)
        info_card.pack(fill=tk.X, pady=(0, 12))
        tk.Label(info_card,
                 text="💡 输入歌曲 ID（每行一个），从网页 URL 获取：music.163.com/#/song?id=123456",
                 font=('微软雅黑', 9),
                 bg=COLORS['accent_light'],
                 fg=COLORS['text'], wraplength=600, justify=tk.LEFT).pack(anchor=tk.W)

        # ID 输入区
        id_label = tk.Label(container, text="歌曲 ID（每行一个）",
                            font=('微软雅黑', 10, 'bold'),
                            bg=COLORS['card'], fg=COLORS['text'], anchor=tk.W)
        id_label.pack(fill=tk.X, pady=(0, 4))

        text_container = tk.Frame(container, bg=COLORS['card'],
                                  highlightbackground=COLORS['card_border'],
                                  highlightthickness=1)
        text_container.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        self.songs_text = tk.Text(text_container, height=6,
                                   font=('Consolas', 11),
                                   bg=COLORS['input_bg'], fg=COLORS['text'],
                                   relief='flat', borderwidth=0,
                                   padx=8, pady=6)
        scrollbar = tk.Scrollbar(text_container, orient=tk.VERTICAL,
                                  command=self.songs_text.yview,
                                  bg=COLORS['bg'])
        self.songs_text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.songs_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        saved_ids = self.config.get('song_ids', [])
        if saved_ids:
            self.songs_text.insert(tk.END, '\n'.join(map(str, saved_ids)))

        # 配置卡片
        cfg_card = tk.LabelFrame(container, text=" 下载设置 ", font=('微软雅黑', 10, 'bold'),
                                  bg=COLORS['card'], fg=COLORS['accent'],
                                  padx=14, pady=12,
                                  highlightbackground=COLORS['card_border'],
                                  highlightthickness=1)
        cfg_card.pack(fill=tk.X, pady=5)

        row = tk.Frame(cfg_card, bg=COLORS['card'])
        row.pack(fill=tk.X, pady=3)
        tk.Label(row, text="📁 保存目录", font=('微软雅黑', 10),
                 bg=COLORS['card'], fg=COLORS['text'], width=9, anchor=tk.W).pack(side=tk.LEFT)
        self.songs_dir_var = tk.StringVar()
        tk.Entry(row, textvariable=self.songs_dir_var,
                 font=('Consolas', 10),
                 bg=COLORS['input_bg'], fg=COLORS['text'],
                 relief='solid', bd=1, width=45).pack(side=tk.LEFT, padx=8, fill=tk.X, expand=True)
        ttk.Button(row, text="浏览...",
                   command=lambda: self._browse_dir(self.songs_dir_var),
                   style='Small.TButton').pack(side=tk.RIGHT)

        row2 = tk.Frame(cfg_card, bg=COLORS['card'])
        row2.pack(fill=tk.X, pady=3)
        tk.Label(row2, text="🎵 音质", font=('微软雅黑', 10),
                 bg=COLORS['card'], fg=COLORS['text'], width=9, anchor=tk.W).pack(side=tk.LEFT)
        self.songs_quality_var = tk.StringVar(value="exhigh")
        ttk.Combobox(row2, textvariable=self.songs_quality_var,
                     values=["exhigh (320k)", "higher (192k)", "standard (128k)"],
                     state="readonly", width=18).pack(side=tk.LEFT, padx=8)

    # ── 标签页: 专辑下载 ──────────────────────────────────

    def _build_tab_album(self):
        container = tk.Frame(self.tab_album, bg=COLORS['card'])
        container.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)

        info_card = tk.Frame(container, bg=COLORS['accent_light'],
                             highlightbackground=COLORS['accent'],
                             highlightthickness=1, padx=12, pady=10)
        info_card.pack(fill=tk.X, pady=(0, 12))
        tk.Label(info_card,
                 text="💡 输入专辑 ID 下载整张专辑。从网页 URL 获取：music.163.com/#/album?id=789012",
                 font=('微软雅黑', 9),
                 bg=COLORS['accent_light'],
                 fg=COLORS['text'], wraplength=600, justify=tk.LEFT).pack(anchor=tk.W)

        # 专辑信息卡片
        album_card = tk.LabelFrame(container, text=" 专辑信息 ", font=('微软雅黑', 10, 'bold'),
                                    bg=COLORS['card'], fg=COLORS['accent'],
                                    padx=14, pady=12,
                                    highlightbackground=COLORS['card_border'],
                                    highlightthickness=1)
        album_card.pack(fill=tk.X, pady=5)

        # ID 行
        row1 = tk.Frame(album_card, bg=COLORS['card'])
        row1.pack(fill=tk.X, pady=4)
        tk.Label(row1, text="🆔 专辑 ID", font=('微软雅黑', 10),
                 bg=COLORS['card'], fg=COLORS['text'], width=9, anchor=tk.W).pack(side=tk.LEFT)
        self.album_id_var = tk.StringVar(value=str(self.config.get('album_id', '')))
        tk.Entry(row1, textvariable=self.album_id_var,
                 font=('Consolas', 11, 'bold'),
                 bg=COLORS['input_bg'], fg=COLORS['accent'],
                 relief='solid', bd=1, width=16).pack(side=tk.LEFT, padx=8)
        ttk.Button(row1, text="🔍 查询专辑信息",
                   command=self._query_album,
                   style='Small.TButton').pack(side=tk.LEFT, padx=4)

        # 分隔线
        sep_line = tk.Frame(album_card, bg=COLORS['divider'], height=1)
        sep_line.pack(fill=tk.X, pady=6)

        # 专辑信息显示
        info_grid = tk.Frame(album_card, bg=COLORS['card'])
        info_grid.pack(fill=tk.X, pady=2)

        # 专辑名称
        name_cell = tk.Frame(info_grid, bg=COLORS['card'])
        name_cell.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        tk.Label(name_cell, text="专辑名称", font=('微软雅黑', 9),
                 bg=COLORS['card'], fg=COLORS['text_secondary']).pack(anchor=tk.W)
        self.album_name_var = tk.StringVar(value="（填入 ID 后查询）")
        tk.Label(name_cell, textvariable=self.album_name_var,
                 font=('微软雅黑', 11, 'bold'),
                 bg=COLORS['card'], fg=COLORS['text']).pack(anchor=tk.W, pady=(2, 0))

        # 歌曲数量
        count_cell = tk.Frame(info_grid, bg=COLORS['card'])
        count_cell.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        tk.Label(count_cell, text="歌曲数量", font=('微软雅黑', 9),
                 bg=COLORS['card'], fg=COLORS['text_secondary']).pack(anchor=tk.W)
        self.album_count_var = tk.StringVar(value="-")
        tk.Label(count_cell, textvariable=self.album_count_var,
                 font=('微软雅黑', 11, 'bold'),
                 bg=COLORS['card'], fg=COLORS['success']).pack(anchor=tk.W, pady=(2, 0))

        # 保存设置卡片
        save_card = tk.LabelFrame(container, text=" 保存设置 ", font=('微软雅黑', 10, 'bold'),
                                   bg=COLORS['card'], fg=COLORS['accent'],
                                   padx=14, pady=12,
                                   highlightbackground=COLORS['card_border'],
                                   highlightthickness=1)
        save_card.pack(fill=tk.X, pady=5)

        row_s1 = tk.Frame(save_card, bg=COLORS['card'])
        row_s1.pack(fill=tk.X, pady=3)
        tk.Label(row_s1, text="📁 保存目录", font=('微软雅黑', 10),
                 bg=COLORS['card'], fg=COLORS['text'], width=9, anchor=tk.W).pack(side=tk.LEFT)
        self.album_dir_var = tk.StringVar()
        tk.Entry(row_s1, textvariable=self.album_dir_var,
                 font=('Consolas', 10),
                 bg=COLORS['input_bg'], fg=COLORS['text'],
                 relief='solid', bd=1, width=45).pack(side=tk.LEFT, padx=8, fill=tk.X, expand=True)
        ttk.Button(row_s1, text="浏览...",
                   command=lambda: self._browse_dir(self.album_dir_var),
                   style='Small.TButton').pack(side=tk.RIGHT)

        row_s2 = tk.Frame(save_card, bg=COLORS['card'])
        row_s2.pack(fill=tk.X, pady=3)
        tk.Label(row_s2, text="🎵 音质", font=('微软雅黑', 10),
                 bg=COLORS['card'], fg=COLORS['text'], width=9, anchor=tk.W).pack(side=tk.LEFT)
        self.album_quality_var = tk.StringVar(value="exhigh")
        ttk.Combobox(row_s2, textvariable=self.album_quality_var,
                     values=["exhigh (320k)", "higher (192k)", "standard (128k)"],
                     state="readonly", width=18).pack(side=tk.LEFT, padx=8)

    # ── 标签页: Cookies 教程 ──────────────────────────────

    def _build_tab_cookies(self):
        """Cookies 获取教程标签页"""
        container = tk.Frame(self.tab_cookies, bg=COLORS['card'])
        container.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)

        # 顶部说明
        header_card = tk.Frame(container, bg=COLORS['accent_light'],
                               highlightbackground=COLORS['accent'],
                               highlightthickness=1, padx=14, pady=12)
        header_card.pack(fill=tk.X, pady=(0, 12))
        tk.Label(header_card,
                 text="🍪 使用前必须先获取 Cookies！否则无法下载付费/高品质歌曲。请选择下面任意一种方法。",
                 font=('微软雅黑', 9),
                 bg=COLORS['accent_light'],
                 fg=COLORS['text'], wraplength=620, justify=tk.LEFT).pack(anchor=tk.W)

        # 使用 Canvas + Scrollbar 支持滚动
        canvas = tk.Canvas(container, bg=COLORS['card'],
                           highlightthickness=0, bd=0)
        scrollbar = ttk.Scrollbar(container, orient=tk.VERTICAL, command=canvas.yview)
        scroll_frame = tk.Frame(canvas, bg=COLORS['card'])

        scroll_frame.bind("<Configure>",
                          lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scroll_frame, anchor=tk.NW, width=0)
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 让 Canvas 宽度跟随父容器
        def _on_configure(event):
            canvas.itemconfig(1, width=event.width)
        canvas.bind("<Configure>", _on_configure)

        # 绑定鼠标滚轮
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        # ── 方法 A ──
        method_a_card = tk.LabelFrame(scroll_frame, text=" 方法 A：从浏览器 F12 复制（推荐·无需装任何东西）",
                                       font=('微软雅黑', 10, 'bold'),
                                       bg=COLORS['card'], fg=COLORS['success'],
                                       padx=14, pady=10,
                                       highlightbackground=COLORS['card_border'],
                                       highlightthickness=1)
        method_a_card.pack(fill=tk.X, pady=4)

        steps_a = [
            ("1", "用 Chrome 或 Edge 打开网易云音乐官网：", "https://music.163.com"),
            ("2", "登录你的账号", "（建议使用手机号/邮箱登录，确保 cookies 有效）"),
            ("3", f"按键盘 ", "F12", " 打开开发者工具"),
            ("4", "点顶部菜单 ", "Application", "（应用）选项卡"),
            ("5", "左侧展开 ", "Cookies → music.163.com"),
            ("6", "点任意一条记录 → 按 ", "Ctrl+A", " 全选 → 按 ", "Ctrl+C", " 复制"),
            ("7", "回到本程序，点底部按钮「📤 从剪贴板导出」自动转换"),
        ]
        for i, parts in enumerate(steps_a):
            row = tk.Frame(method_a_card, bg=COLORS['card'])
            row.pack(fill=tk.X, pady=3)
            # 序号圆点
            dot = tk.Label(row, text=f"  {parts[0]}  ", font=('微软雅黑', 9, 'bold'),
                           bg=COLORS['accent'], fg='white',
                           width=3, height=1)
            dot.pack(side=tk.LEFT, padx=(0, 8))
            dot.configure(relief='flat', bd=0)

            # 步骤文本（支持内联高亮）
            step_text = tk.Text(row, font=('微软雅黑', 9),
                                bg=COLORS['card'], fg=COLORS['text'],
                                relief='flat', bd=0,
                                height=1, wrap=tk.WORD,
                                padx=0, pady=0)
            step_text.pack(side=tk.LEFT, fill=tk.X, expand=True)

            # 插入带高亮的文本
            step_text.tag_config("normal", font=('微软雅黑', 9), foreground=COLORS['text'])
            step_text.tag_config("hl", font=('微软雅黑', 9, 'bold'), foreground=COLORS['accent'])
            step_text.tag_config("link", font=('Consolas', 9), foreground=COLORS['accent'])
            for j, segment in enumerate(parts[1:]):
                if j % 2 == 0:
                    step_text.insert(tk.END, segment, "normal")
                else:
                    step_text.insert(tk.END, segment, "hl")
            step_text.configure(state=tk.DISABLED, height=1)

        # ── 方法 B ──
        method_b_card = tk.LabelFrame(scroll_frame, text=" 方法 B：Console 控制台提取（最快速）",
                                       font=('微软雅黑', 10, 'bold'),
                                       bg=COLORS['card'], fg=COLORS['warning'],
                                       padx=14, pady=10,
                                       highlightbackground=COLORS['card_border'],
                                       highlightthickness=1)
        method_b_card.pack(fill=tk.X, pady=6)

        steps_b = [
            ("1", "登录 ", "https://music.163.com"),
            ("2", "按 ", "F12", " → 点顶部 ", "Console", "（控制台）"),
            ("3", "在下方输入框粘贴以下代码后按 Enter："),
        ]
        for i, parts in enumerate(steps_b):
            row = tk.Frame(method_b_card, bg=COLORS['card'])
            row.pack(fill=tk.X, pady=3)
            dot = tk.Label(row, text=f"  {parts[0]}  ", font=('微软雅黑', 9, 'bold'),
                           bg=COLORS['accent'], fg='white',
                           width=3, height=1)
            dot.pack(side=tk.LEFT, padx=(0, 8))

            step_text = tk.Text(row, font=('微软雅黑', 9),
                                bg=COLORS['card'], fg=COLORS['text'],
                                relief='flat', bd=0,
                                height=1, wrap=tk.WORD,
                                padx=0, pady=0)
            step_text.pack(side=tk.LEFT, fill=tk.X, expand=True)
            step_text.tag_config("normal", font=('微软雅黑', 9), foreground=COLORS['text'])
            step_text.tag_config("hl", font=('微软雅黑', 9, 'bold'), foreground=COLORS['accent'])
            for j, segment in enumerate(parts[1:]):
                if j % 2 == 0:
                    step_text.insert(tk.END, segment, "normal")
                else:
                    step_text.insert(tk.END, segment, "hl")
            step_text.configure(state=tk.DISABLED, height=1)

        # 代码框
        code_bg = '#2d2d2d'
        code_frame = tk.Frame(method_b_card, bg=code_bg, padx=10, pady=8)
        code_frame.pack(fill=tk.X, pady=(6, 4), padx=(32, 0))

        code_text = '''console.log(document.cookie.split(";").join("\\n"))'''

        code_label = tk.Text(code_frame, font=('Consolas', 10),
                             bg=code_bg, fg='#89d185',
                             relief='flat', bd=0,
                             height=2, wrap=tk.WORD,
                             padx=4, pady=4)
        code_label.insert(tk.END, code_text)
        code_label.configure(state=tk.DISABLED)
        code_label.pack(fill=tk.X)

        tk.Label(method_b_card,
                 text="→ 全选输出结果 (Ctrl+A) → 复制 (Ctrl+C) → 点下方「📤 从剪贴板导出」",
                 font=('微软雅黑', 9, 'bold'),
                 bg=COLORS['card'], fg=COLORS['text'],
                 anchor=tk.W, wraplength=550).pack(anchor=tk.W, pady=(2, 0), padx=(32, 0))

        # ── 方法 C ──
        method_c_card = tk.LabelFrame(scroll_frame, text=" 方法 C：EditThisCookie 浏览器扩展",
                                       font=('微软雅黑', 10, 'bold'),
                                       bg=COLORS['card'], fg=COLORS['text_secondary'],
                                       padx=14, pady=10,
                                       highlightbackground=COLORS['card_border'],
                                       highlightthickness=1)
        method_c_card.pack(fill=tk.X, pady=4)

        steps_c = [
            ("1", "打开 Chrome 扩展商店安装 ", "EditThisCookie", "（或从本目录拖入 CRX）"),
            ("2", "登录 ", "https://music.163.com"),
            ("3", "点浏览器右上角的 ", "饼干图标", " → 点 ", "Export", " 导出"),
            ("4", "保存为 ", "cookies.json", " 到本程序目录"),
            ("5", "然后点下方「📤 从剪贴板导出」，或双击： ", "获取Cookies.bat"),
        ]
        for i, parts in enumerate(steps_c):
            row = tk.Frame(method_c_card, bg=COLORS['card'])
            row.pack(fill=tk.X, pady=3)
            dot = tk.Label(row, text=f"  {parts[0]}  ", font=('微软雅黑', 9, 'bold'),
                           bg=COLORS['accent'], fg='white',
                           width=3, height=1)
            dot.pack(side=tk.LEFT, padx=(0, 8))

            step_text = tk.Text(row, font=('微软雅黑', 9),
                                bg=COLORS['card'], fg=COLORS['text'],
                                relief='flat', bd=0,
                                height=1, wrap=tk.WORD,
                                padx=0, pady=0)
            step_text.pack(side=tk.LEFT, fill=tk.X, expand=True)
            step_text.tag_config("normal", font=('微软雅黑', 9), foreground=COLORS['text'])
            step_text.tag_config("hl", font=('微软雅黑', 9, 'bold'), foreground=COLORS['accent'])
            for j, segment in enumerate(parts[1:]):
                if j % 2 == 0:
                    step_text.insert(tk.END, segment, "normal")
                else:
                    step_text.insert(tk.END, segment, "hl")
            step_text.configure(state=tk.DISABLED, height=1)

        # ── 底部操作栏 ──
        action_bar = tk.Frame(scroll_frame, bg=COLORS['card'])
        action_bar.pack(fill=tk.X, pady=(12, 0))

        self._make_button(action_bar, "📤  从剪贴板导出 Cookies",
                          self._export_cookies, small=False).pack(side=tk.LEFT, padx=2)

        ttk.Button(action_bar, text="📂  打开程序目录",
                   command=lambda: os.startfile(BASE_DIR),
                   style='Small.TButton').pack(side=tk.LEFT, padx=4)

        tk.Label(action_bar, text="导出成功后会显示在日志区",
                 font=('微软雅黑', 8),
                 bg=COLORS['card'], fg=COLORS['text_muted']).pack(side=tk.LEFT, padx=8)

        # 底部留白
        tk.Frame(scroll_frame, bg=COLORS['card'], height=16).pack(fill=tk.X)

    # ── 配置同步 ──────────────────────────────────────────

    def _load_config(self):
        """加载配置"""
        default = {
            "cookies_file": "cookies.txt",
            "output_dir": "网易云音乐下载",
            "quality": "exhigh",
            "max_count": 99999,
            "mode": "liked",
            "song_ids": [],
            "album_id": 0
        }
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            for k, v in default.items():
                cfg.setdefault(k, v)
            return cfg
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(default, f, ensure_ascii=False, indent=2)
        return default

    def _save_config(self):
        """保存配置到文件"""
        dir_key = {0: 'liked', 1: 'songs', 2: 'album'}
        tab = self.notebook.index(self.notebook.select())
        mode = dir_key.get(tab, 'liked')

        self.config['mode'] = mode

        if mode == 'liked':
            out_dir = self.liked_dir_var.get().strip() or self.config.get('output_dir', '网易云音乐下载')
            self.config['output_dir'] = out_dir
            q = self._parse_quality(self.liked_quality_var.get())
            self.config['quality'] = q
            try:
                self.config['max_count'] = int(self.liked_count_var.get())
            except ValueError:
                pass

        elif mode == 'songs':
            out_dir = self.songs_dir_var.get().strip() or self.config.get('output_dir', '网易云音乐下载')
            self.config['output_dir'] = out_dir
            q = self._parse_quality(self.songs_quality_var.get())
            self.config['quality'] = q
            raw = self.songs_text.get("1.0", tk.END).strip()
            ids = []
            for line in raw.split('\n'):
                line = line.strip()
                if line and line.isdigit():
                    ids.append(int(line))
            self.config['song_ids'] = ids

        elif mode == 'album':
            out_dir = self.album_dir_var.get().strip() or self.config.get('output_dir', '网易云音乐下载')
            self.config['output_dir'] = out_dir
            q = self._parse_quality(self.album_quality_var.get())
            self.config['quality'] = q
            try:
                self.config['album_id'] = int(self.album_id_var.get())
            except ValueError:
                pass

        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)

    def _parse_quality(self, val):
        if '320' in val:
            return 'exhigh'
        if '192' in val:
            return 'higher'
        return 'standard'

    def _update_config_display(self):
        """从配置更新界面显示"""
        out_dir = self.config.get('output_dir', '网易云音乐下载')
        if not os.path.isabs(out_dir):
            out_dir = os.path.join(BASE_DIR, out_dir)
        self.liked_dir_var.set(out_dir)
        self.songs_dir_var.set(out_dir)
        self.album_dir_var.set(out_dir)

        quality = self.config.get('quality', 'exhigh')
        q_map = {'exhigh': "exhigh (320k)", 'higher': "higher (192k)", 'standard': "standard (128k)"}
        q_text = q_map.get(quality, "exhigh (320k)")
        self.liked_quality_var.set(q_text)
        self.songs_quality_var.set(q_text)
        self.album_quality_var.set(q_text)

        self.liked_count_var.set(str(self.config.get('max_count', 99999)))

        mode = self.config.get('mode', 'liked')
        mode_idx = {'liked': 0, 'songs': 1, 'album': 2}
        if mode in mode_idx:
            self.notebook.select(mode_idx[mode])

    # ── 动作 ──────────────────────────────────────────────

    def _browse_dir(self, var):
        d = filedialog.askdirectory(title="选择保存目录")
        if d:
            var.set(d)

    def _open_config(self):
        """用记事本打开 config.json"""
        os.startfile(CONFIG_FILE)

    def _open_output_dir(self):
        """打开输出目录"""
        out_dir = self.config.get('output_dir', '网易云音乐下载')
        if not os.path.isabs(out_dir):
            out_dir = os.path.join(BASE_DIR, out_dir)
        os.makedirs(out_dir, exist_ok=True)
        os.startfile(out_dir)

    def _export_cookies(self):
        """从剪贴板导出并转换 cookies"""
        self.log("[Cookies] 正在从剪贴板读取...")
        data = get_clipboard()
        if not data:
            self.log("[Cookies] 剪贴板为空！请先按 F12 复制 cookies")
            return

        json_path = os.path.join(BASE_DIR, "cookies.json")
        try:
            parsed = json.loads(data)
            formatted = json.dumps(parsed, ensure_ascii=False, indent=2)
            with open(json_path, 'w', encoding='utf-8') as f:
                f.write(formatted)
            self.log(f"[Cookies] 已保存 JSON（{len(parsed)} 条记录）")
        except json.JSONDecodeError:
            with open(json_path, 'w', encoding='utf-8') as f:
                f.write(data)
            lines = [l for l in data.split('\n') if l.strip()]
            self.log(f"[Cookies] 已保存文本（{len(lines)} 行）")

        from convert_cookies import convert
        txt_path = convert(json_path)
        if os.path.exists(txt_path):
            self.log(f"[Cookies] 转换成功: {txt_path}")
        else:
            self.log("[Cookies] 转换失败")

    def _query_album(self):
        """查询专辑信息"""
        album_id = self.album_id_var.get().strip()
        if not album_id or not album_id.isdigit():
            messagebox.showwarning("提示", "请输入有效的专辑 ID")
            return

        self.log(f"[查询] 获取专辑信息 (ID: {album_id})...")

        def query():
            cookie_str = core.load_cookies(
                self._resolve_path(self.config.get('cookies_file', 'cookies.txt')))
            if not cookie_str:
                self.log("[错误] Cookies 未配置，请先导出 Cookies")
                return
            data = core.get_album_detail(int(album_id), cookie_str)
            if data:
                songs = data.get('songs', [])
                self.root.after(0, lambda: self.album_name_var.set(
                    data.get('album_name', f'专辑_{album_id}')))
                self.root.after(0, lambda: self.album_count_var.set(f"{len(songs)} 首"))
                self.log(f"[查询] 专辑: {data.get('album_name')}, 共 {len(songs)} 首歌曲")
            else:
                self.root.after(0, lambda: self.album_name_var.set("查询失败"))
                self.log("[查询] 未找到专辑，请检查 ID")

        threading.Thread(target=query, daemon=True).start()

    def _resolve_path(self, path):
        if not os.path.isabs(path):
            return os.path.join(BASE_DIR, path)
        return path

    def _start_download(self):
        """开始下载（后台线程）"""
        self._save_config()

        self.log("=" * 50)
        self.log("开始下载任务...")
        self.log("=" * 50)

        self.download_btn.configure(state=tk.DISABLED, text="⏳  下载中...")
        self.progress.start(10)
        self.status_var.set("正在下载...")

        threading.Thread(target=self._run_download, daemon=True).start()

    def _run_download(self):
        """后台执行下载"""
        try:
            old_stdout = sys.stdout

            class LogRedirect:
                def __init__(self, app):
                    self.app = app
                def write(self, text):
                    if text.strip():
                        self.app.log(text.rstrip())
                def flush(self):
                    pass

            sys.stdout = LogRedirect(self)

            cfg = dict(self.config)
            cfg['cookies_file'] = self._resolve_path(cfg.get('cookies_file', 'cookies.txt'))
            out_dir = cfg.get('output_dir', '网易云音乐下载')
            if not os.path.isabs(out_dir):
                out_dir = os.path.join(BASE_DIR, out_dir)
            cfg['output_dir'] = out_dir

            cookie_str = core.load_cookies(cfg['cookies_file'])
            if not cookie_str:
                self.root.after(0, lambda: self._download_done(False))
                return

            os.makedirs(out_dir, exist_ok=True)

            mode = cfg.get('mode', 'liked')
            if mode == 'liked':
                core.mode_liked(cookie_str, cfg)
            elif mode == 'songs':
                core.mode_songs(cookie_str, cfg)
            elif mode == 'album':
                core.mode_album(cookie_str, cfg)

            self.root.after(0, lambda: self._download_done(True))

        except Exception as e:
            self.log(f"\n[错误] {e}")
            self.root.after(0, lambda: self._download_done(False))
        finally:
            sys.stdout = old_stdout

    def _download_done(self, success):
        """下载完成回调"""
        self.download_btn.configure(state=tk.NORMAL, text="▶  开始下载")
        self.progress.stop()
        if success:
            self.status_var.set("下载完成 ✓")
            self.log("\n下载任务完成！")
        else:
            self.status_var.set("下载失败 ✗")
            self.log("\n下载任务失败，请检查配置")

    # ── 工具 ──────────────────────────────────────────────

    def log(self, text):
        """向日志区追加文字（线程安全）"""
        def append():
            self.log_text.insert(tk.END, text + '\n')
            self.log_text.see(tk.END)
        if threading.current_thread() is threading.main_thread():
            append()
        else:
            self.root.after(0, append)

    def _on_tab_change(self, event=None):
        """标签页切换时同步配置显示"""
        tab = self.notebook.index(self.notebook.select())
        names = {0: "点赞歌曲模式", 1: "指定歌曲模式", 2: "专辑下载模式", 3: "Cookies 设置教程"}
        self.status_var.set(names.get(tab, "就绪"))

    def _on_close(self):
        """关闭窗口"""
        self._save_config()
        self.root.destroy()

    def run(self):
        """启动应用"""
        self.root.mainloop()


# ═══════════════════════════════════════════════════════════
#  入口
# ═══════════════════════════════════════════════════════════

if __name__ == "__main__":
    app = App()
    app.run()
