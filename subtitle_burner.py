#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FFmpeg字幕烧录工具
基于合并脚本.bat创建的可视化应用程序
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import subprocess
import threading
import os
import re
from pathlib import Path
from datetime import timedelta


class SubtitleBurnerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("FFmpeg 字幕烧录工具")
        self.root.geometry("900x750")
        self.root.resizable(True, True)
        
        # 设置全局字体大小
        self.default_font = ('Microsoft YaHei UI', 11)
        self.large_font = ('Microsoft YaHei UI', 12)
        self.button_font = ('Microsoft YaHei UI', 11, 'bold')
        
        # 进程控制
        self.process = None
        self.is_processing = False
        self.cancel_requested = False
        
        # 初始化界面
        self._create_widgets()
        
    def _create_widgets(self):
        """创建所有界面组件"""
        # 主容器
        main_frame = ttk.Frame(self.root, padding="15")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # ===== 文件选择区域 =====
        file_frame = ttk.LabelFrame(main_frame, text="文件选择", padding="10")
        file_frame.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        file_frame.columnconfigure(1, weight=1)
        
        # 视频文件
        ttk.Label(file_frame, text="视频文件:", font=self.large_font).grid(
            row=0, column=0, sticky=tk.W, pady=5)
        self.video_path = tk.StringVar()
        video_entry = ttk.Entry(file_frame, textvariable=self.video_path, font=self.default_font)
        video_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5, pady=5)
        ttk.Button(file_frame, text="浏览...", command=self._select_video_file,
                   width=10).grid(row=0, column=2, pady=5)
        
        # 字幕文件
        ttk.Label(file_frame, text="字幕文件:", font=self.large_font).grid(
            row=1, column=0, sticky=tk.W, pady=5)
        self.subtitle_path = tk.StringVar()
        subtitle_entry = ttk.Entry(file_frame, textvariable=self.subtitle_path, font=self.default_font)
        subtitle_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=5, pady=5)
        ttk.Button(file_frame, text="浏览...", command=self._select_subtitle_file,
                   width=10).grid(row=1, column=2, pady=5)
        
        # 输出文件
        ttk.Label(file_frame, text="输出文件:", font=self.large_font).grid(
            row=2, column=0, sticky=tk.W, pady=5)
        self.output_path = tk.StringVar()
        output_entry = ttk.Entry(file_frame, textvariable=self.output_path, font=self.default_font)
        output_entry.grid(row=2, column=1, sticky=(tk.W, tk.E), padx=5, pady=5)
        ttk.Button(file_frame, text="浏览...", command=self._select_output_file,
                   width=10).grid(row=2, column=2, pady=5)
        
        # ===== 编码参数设置区域 =====
        param_frame = ttk.LabelFrame(main_frame, text="编码参数设置", padding="10")
        param_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # CRF设置
        ttk.Label(param_frame, text="CRF (质量):", font=self.large_font).grid(
            row=0, column=0, sticky=tk.W, padx=(0, 10), pady=5)
        self.crf_var = tk.StringVar(value="18")
        crf_spinbox = ttk.Spinbox(param_frame, from_=0, to=51, textvariable=self.crf_var,
                                   width=10, font=self.default_font)
        crf_spinbox.grid(row=0, column=1, sticky=tk.W, pady=5)
        ttk.Label(param_frame, text="(0-51, 越小质量越好)", font=self.default_font).grid(
            row=0, column=2, sticky=tk.W, padx=(5, 0), pady=5)
        
        # 编码预设
        ttk.Label(param_frame, text="编码预设:", font=self.large_font).grid(
            row=1, column=0, sticky=tk.W, padx=(0, 10), pady=5)
        self.preset_var = tk.StringVar(value="slow")
        preset_combo = ttk.Combobox(param_frame, textvariable=self.preset_var,
                                    values=['ultrafast', 'superfast', 'veryfast', 'faster',
                                           'fast', 'medium', 'slow', 'slower', 'veryslow'],
                                    width=12, font=self.default_font, state='readonly')
        preset_combo.grid(row=1, column=1, sticky=tk.W, pady=5)
        ttk.Label(param_frame, text="(slow性能与质量平衡较好)", font=self.default_font).grid(
            row=1, column=2, sticky=tk.W, padx=(5, 0), pady=5)
        
        # 音频码率
        ttk.Label(param_frame, text="音频码率:", font=self.large_font).grid(
            row=2, column=0, sticky=tk.W, padx=(0, 10), pady=5)
        self.audio_bitrate_var = tk.StringVar(value="128k")
        audio_combo = ttk.Combobox(param_frame, textvariable=self.audio_bitrate_var,
                                   values=['96k', '128k', '192k', '256k', '320k'],
                                   width=12, font=self.default_font)
        audio_combo.grid(row=2, column=1, sticky=tk.W, pady=5)
        ttk.Label(param_frame, text="(128k为标准质量)", font=self.default_font).grid(
            row=2, column=2, sticky=tk.W, padx=(5, 0), pady=5)
        
        # ===== 进度显示区域 =====
        progress_frame = ttk.LabelFrame(main_frame, text="处理进度", padding="10")
        progress_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        progress_frame.columnconfigure(0, weight=1)
        
        # 进度条
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var,
                                           maximum=100, length=400, mode='determinate')
        self.progress_bar.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        
        # 状态标签
        self.status_label = ttk.Label(progress_frame, text="就绪", font=self.large_font,
                                      foreground="blue")
        self.status_label.grid(row=1, column=0, sticky=tk.W)
        
        # ===== 控制按钮区域 =====
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=3, column=0, columnspan=3, pady=(0, 10))
        
        self.start_button = tk.Button(button_frame, text="开始处理", command=self._start_processing,
                                      font=self.button_font, bg="#4CAF50", fg="white",
                                      padx=20, pady=10, cursor="hand2")
        self.start_button.grid(row=0, column=0, padx=5)
        
        self.cancel_button = tk.Button(button_frame, text="取消处理", command=self._cancel_processing,
                                       font=self.button_font, bg="#f44336", fg="white",
                                       padx=20, pady=10, cursor="hand2", state=tk.DISABLED)
        self.cancel_button.grid(row=0, column=1, padx=5)
        
        self.clear_button = tk.Button(button_frame, text="清空设置", command=self._clear_all,
                                      font=self.button_font, bg="#2196F3", fg="white",
                                      padx=20, pady=10, cursor="hand2")
        self.clear_button.grid(row=0, column=2, padx=5)
        
        self.help_button = tk.Button(button_frame, text="使用说明", command=self._show_help,
                                     font=self.button_font, bg="#FF9800", fg="white",
                                     padx=20, pady=10, cursor="hand2")
        self.help_button.grid(row=0, column=3, padx=5)
        
        # ===== 日志区域 =====
        log_frame = ttk.LabelFrame(main_frame, text="处理日志", padding="10")
        log_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 5))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(4, weight=1)
        
        # 日志文本框
        self.log_text = scrolledtext.ScrolledText(log_frame, height=12, font=self.default_font,
                                                   wrap=tk.WORD)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 日志控制按钮
        log_button_frame = ttk.Frame(log_frame)
        log_button_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(5, 0))
        
        ttk.Button(log_button_frame, text="复制日志", command=self._copy_log).grid(
            row=0, column=0, padx=(0, 5))
        ttk.Button(log_button_frame, text="清空日志", command=self._clear_log).grid(
            row=0, column=1)
        
        # 初始化日志
        self._log("程序启动，等待操作...")
        
    def _select_video_file(self):
        """选择视频文件"""
        filename = filedialog.askopenfilename(
            title="选择视频文件",
            filetypes=[
                ("视频文件", "*.mp4 *.avi *.mkv *.flv *.mov *.wmv *.webm"),
                ("所有文件", "*.*")
            ]
        )
        if filename:
            self.video_path.set(filename)
            self._auto_generate_output_name()
            self._log(f"已选择视频文件: {filename}")
    
    def _select_subtitle_file(self):
        """选择字幕文件"""
        filename = filedialog.askopenfilename(
            title="选择字幕文件",
            filetypes=[
                ("字幕文件", "*.ass *.srt *.ssa"),
                ("所有文件", "*.*")
            ]
        )
        if filename:
            self.subtitle_path.set(filename)
            self._log(f"已选择字幕文件: {filename}")
    
    def _select_output_file(self):
        """选择输出文件"""
        filename = filedialog.asksaveasfilename(
            title="选择输出文件",
            defaultextension=".mp4",
            filetypes=[
                ("MP4视频", "*.mp4"),
                ("所有文件", "*.*")
            ]
        )
        if filename:
            self.output_path.set(filename)
            self._log(f"已设置输出文件: {filename}")
    
    def _auto_generate_output_name(self):
        """根据视频文件自动生成输出文件名"""
        video_file = self.video_path.get()
        if not video_file:
            return
        
        # 如果输出路径已经设置，不自动覆盖
        if self.output_path.get():
            return
        
        # 生成输出文件名
        path = Path(video_file)
        output_name = path.stem + "_字幕.mp4"
        output_path = path.parent / output_name
        self.output_path.set(str(output_path))
        self._log(f"自动生成输出文件名: {output_path}")
    
    def _validate_inputs(self):
        """验证输入参数"""
        video = self.video_path.get()
        subtitle = self.subtitle_path.get()
        output = self.output_path.get()
        
        if not video:
            messagebox.showerror("错误", "请选择视频文件！")
            return False
        
        if not subtitle:
            messagebox.showerror("错误", "请选择字幕文件！")
            return False
        
        if not output:
            messagebox.showerror("错误", "请设置输出文件！")
            return False
        
        if not os.path.exists(video):
            messagebox.showerror("错误", f"视频文件不存在:\n{video}")
            return False
        
        if not os.path.exists(subtitle):
            messagebox.showerror("错误", f"字幕文件不存在:\n{subtitle}")
            return False
        
        if os.path.exists(output):
            if not messagebox.askyesno("确认", f"输出文件已存在，是否覆盖?\n{output}"):
                return False
        
        # 验证CRF值
        try:
            crf = int(self.crf_var.get())
            if not (0 <= crf <= 51):
                messagebox.showerror("错误", "CRF值必须在0-51之间！")
                return False
        except ValueError:
            messagebox.showerror("错误", "CRF值必须是数字！")
            return False
        
        return True
    
    def _start_processing(self):
        """开始处理"""
        if not self._validate_inputs():
            return
        
        # 禁用开始按钮，启用取消按钮
        self.start_button.config(state=tk.DISABLED)
        self.cancel_button.config(state=tk.NORMAL)
        self.is_processing = True
        self.cancel_requested = False
        
        # 重置进度
        self.progress_var.set(0)
        self.status_label.config(text="正在处理...", foreground="green")
        
        # 在新线程中执行FFmpeg
        thread = threading.Thread(target=self._run_ffmpeg, daemon=True)
        thread.start()
    
    def _cancel_processing(self):
        """取消处理"""
        if messagebox.askyesno("确认", "确定要取消当前处理吗？"):
            self.cancel_requested = True
            self._log("正在取消处理...")
            self.status_label.config(text="正在取消...", foreground="orange")
            
            if self.process:
                try:
                    self.process.terminate()
                except:
                    pass
    
    def _clear_all(self):
        """清空所有设置"""
        if self.is_processing:
            messagebox.showwarning("警告", "正在处理中，无法清空设置！")
            return
        
        self.video_path.set("")
        self.subtitle_path.set("")
        self.output_path.set("")
        self.crf_var.set("18")
        self.preset_var.set("slow")
        self.audio_bitrate_var.set("128k")
        self.progress_var.set(0)
        self.status_label.config(text="就绪", foreground="blue")
        self._log("已清空所有设置")
    
    def _run_ffmpeg(self):
        """运行FFmpeg命令"""
        video = self.video_path.get()
        subtitle = self.subtitle_path.get()
        output = self.output_path.get()
        crf = self.crf_var.get()
        preset = self.preset_var.get()
        audio_bitrate = self.audio_bitrate_var.get()
        
        # 处理字幕文件路径（Windows路径需要特殊处理）
        # 将反斜杠替换为正斜杠，并转义冒号
        subtitle_escaped = subtitle.replace('\\', '/').replace(':', r'\:')
        
        # 构建FFmpeg命令
        cmd = [
            'ffmpeg',
            '-i', video,  # 输入视频
            '-vf', f"subtitles='{subtitle_escaped}'",  # 字幕滤镜
            '-c:v', 'libx264',  # 视频编码器
            '-crf', crf,  # CRF质量
            '-preset', preset,  # 编码预设
            '-c:a', 'aac',  # 音频编码器
            '-b:a', audio_bitrate,  # 音频码率
            '-y',  # 覆盖输出文件
            output  # 输出文件
        ]
        
        self._log("=" * 60)
        self._log("开始处理...")
        self._log(f"视频文件: {video}")
        self._log(f"字幕文件: {subtitle}")
        self._log(f"输出文件: {output}")
        self._log(f"参数: CRF={crf}, 预设={preset}, 音频码率={audio_bitrate}")
        self._log("=" * 60)
        
        try:
            # 先获取视频时长
            duration = self._get_video_duration(video)
            self._log(f"视频时长: {duration}秒")
            
            # 启动FFmpeg进程
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                encoding='utf-8',
                errors='replace',
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            
            # 实时读取输出
            for line in self.process.stdout:
                if self.cancel_requested:
                    break
                
                line = line.strip()
                if line:
                    # 解析进度
                    self._parse_ffmpeg_output(line, duration)
            
            # 等待进程结束
            self.process.wait()
            
            # 检查结果
            if self.cancel_requested:
                self._log("=" * 60)
                self._log("处理已取消")
                self._log("=" * 60)
                self.root.after(0, lambda: self.status_label.config(
                    text="已取消", foreground="orange"))
                # 删除未完成的输出文件
                if os.path.exists(output):
                    try:
                        os.remove(output)
                        self._log("已删除未完成的输出文件")
                    except:
                        pass
            elif self.process.returncode == 0:
                self._log("=" * 60)
                self._log("处理完成！")
                self._log(f"输出文件: {output}")
                self._log("=" * 60)
                self.root.after(0, lambda: self.status_label.config(
                    text="处理完成", foreground="green"))
                self.root.after(0, lambda: self.progress_var.set(100))
                self.root.after(0, lambda: messagebox.showinfo("成功", "字幕烧录完成！"))
            else:
                self._log("=" * 60)
                self._log(f"处理失败！错误代码: {self.process.returncode}")
                self._log("=" * 60)
                self.root.after(0, lambda: self.status_label.config(
                    text="处理失败", foreground="red"))
                self.root.after(0, lambda: messagebox.showerror("错误", "处理失败，请查看日志！"))
        
        except FileNotFoundError:
            self._log("=" * 60)
            self._log("错误: 找不到FFmpeg！")
            self._log("请确保FFmpeg已安装并添加到系统PATH环境变量中。")
            self._log("=" * 60)
            self.root.after(0, lambda: self.status_label.config(
                text="FFmpeg未找到", foreground="red"))
            self.root.after(0, lambda: messagebox.showerror(
                "错误", "找不到FFmpeg！\n请确保FFmpeg已安装并添加到系统PATH中。"))
        
        except Exception as e:
            self._log("=" * 60)
            self._log(f"错误: {str(e)}")
            self._log("=" * 60)
            self.root.after(0, lambda: self.status_label.config(
                text="出错", foreground="red"))
            self.root.after(0, lambda: messagebox.showerror("错误", f"发生错误:\n{str(e)}"))
        
        finally:
            self.process = None
            self.is_processing = False
            self.root.after(0, lambda: self.start_button.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.cancel_button.config(state=tk.DISABLED))
    
    def _get_video_duration(self, video_path):
        """获取视频时长（秒）"""
        try:
            cmd = [
                'ffprobe',
                '-v', 'error',
                '-show_entries', 'format=duration',
                '-of', 'default=noprint_wrappers=1:nokey=1',
                video_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True,
                                   creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            return float(result.stdout.strip())
        except:
            return 0
    
    def _parse_ffmpeg_output(self, line, total_duration):
        """解析FFmpeg输出，更新进度"""
        # 查找时间信息 time=00:00:00.00
        time_match = re.search(r'time=(\d+):(\d+):(\d+\.\d+)', line)
        if time_match and total_duration > 0:
            hours = int(time_match.group(1))
            minutes = int(time_match.group(2))
            seconds = float(time_match.group(3))
            current_time = hours * 3600 + minutes * 60 + seconds
            
            # 计算进度百分比
            progress = (current_time / total_duration) * 100
            progress = min(progress, 99)  # 最多显示99%，完成时才显示100%
            
            # 计算剩余时间
            if progress > 0:
                elapsed = current_time
                total_estimated = (elapsed / progress) * 100
                remaining = total_estimated - elapsed
                remaining_str = str(timedelta(seconds=int(remaining)))
                
                status_text = f"处理中... {progress:.1f}% (剩余时间: {remaining_str})"
            else:
                status_text = f"处理中... {progress:.1f}%"
            
            self.root.after(0, lambda: self.progress_var.set(progress))
            self.root.after(0, lambda: self.status_label.config(text=status_text))
    
    def _log(self, message):
        """添加日志"""
        def append_log():
            self.log_text.insert(tk.END, message + "\n")
            self.log_text.see(tk.END)
        
        if threading.current_thread() == threading.main_thread():
            append_log()
        else:
            self.root.after(0, append_log)
    
    def _copy_log(self):
        """复制日志到剪贴板"""
        log_content = self.log_text.get("1.0", tk.END)
        self.root.clipboard_clear()
        self.root.clipboard_append(log_content)
        messagebox.showinfo("提示", "日志已复制到剪贴板")
    
    def _clear_log(self):
        """清空日志"""
        self.log_text.delete("1.0", tk.END)
        self._log("日志已清空")
    
    def _show_help(self):
        """显示使用说明窗口"""
        help_window = tk.Toplevel(self.root)
        help_window.title("使用说明")
        help_window.geometry("700x600")
        help_window.resizable(True, True)
        
        # 创建主框架
        main_frame = ttk.Frame(help_window, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建带滚动条的文本框
        text_frame = ttk.Frame(main_frame)
        text_frame.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(text_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        help_text = tk.Text(text_frame, wrap=tk.WORD, font=self.default_font,
                           yscrollcommand=scrollbar.set, padx=10, pady=10)
        help_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=help_text.yview)
        
        # 配置文本样式
        help_text.tag_configure("title", font=('Microsoft YaHei UI', 16, 'bold'),
                               foreground="#2196F3", spacing1=10, spacing3=10)
        help_text.tag_configure("heading", font=('Microsoft YaHei UI', 13, 'bold'),
                               foreground="#4CAF50", spacing1=10, spacing3=5)
        help_text.tag_configure("content", font=self.default_font,
                               spacing1=3, spacing3=3)
        help_text.tag_configure("code", font=('Consolas', 10),
                               background="#f5f5f5", spacing1=2, spacing3=2)
        help_text.tag_configure("link", font=self.default_font,
                               foreground="#1976D2", underline=True)
        help_text.tag_configure("star", font=('Microsoft YaHei UI', 12),
                               foreground="#FF9800", spacing1=5, spacing3=5)
        
        # 插入帮助内容
        help_content = """FFmpeg 字幕烧录工具

📖 使用说明

1. 选择文件
   • 点击"浏览"按钮选择视频文件（支持mp4、flv、avi、mkv等格式）
   • 选择字幕文件（支持ass、srt、ssa格式）
   • 输出文件会自动根据视频文件名生成，也可以手动修改

2. 调整参数（可选）
   • CRF (质量): 默认18，范围0-51，数值越小质量越高，文件越大
   • 编码预设: 默认slow，在质量和速度间平衡
   • 音频码率: 默认128k，标准音质

3. 开始处理
   • 点击"开始处理"按钮启动转码
   • 进度条会显示实时进度和预计剩余时间
   • 处理过程中可以随时点击"取消处理"中止

4. 查看结果
   • 处理完成后会弹出提示窗口
   • 日志区域显示详细的处理信息
   • 可以复制日志内容用于问题排查

⚙️ 实现原理

本工具基于FFmpeg多媒体处理框架开发，核心技术包括：

• 视频处理: 使用FFmpeg的subtitles滤镜将字幕渲染到视频帧上，
  实现永久字幕烧录（硬字幕）

• 编码过程: 采用H.264视频编码（libx264）和AAC音频编码，
  确保输出文件的兼容性和质量

• 路径处理: 自动处理Windows路径格式，将反斜杠转换为正斜杠，
  并转义特殊字符，避免FFmpeg参数解析错误

• 进度跟踪: 通过解析FFmpeg的标准输出流中的时间戳信息，
  实时计算处理进度和剩余时间

• 多线程设计: FFmpeg进程在后台线程运行，GUI线程保持响应，
  用户可以随时取消操作

💡 技术栈

• Python 3 + Tkinter (图形界面)
• FFmpeg (音视频处理)
• subprocess (进程管理)
• threading (多线程)

⭐ 开源支持

如果这个工具对您有帮助，欢迎访问GitHub给项目加个小星星！
您的支持是我持续改进的动力 ✨

GitHub: https://github.com/TTZW1001

感谢您的使用和支持！❤️

"""
        
        # 解析并插入格式化的文本
        for line in help_content.split('\n'):
            if line.startswith('FFmpeg 字幕烧录工具'):
                help_text.insert(tk.END, line + '\n', 'title')
            elif line.startswith(('📖', '⚙️', '💡', '⭐')):
                help_text.insert(tk.END, line + '\n', 'heading')
            elif 'GitHub:' in line:
                parts = line.split('GitHub: ')
                help_text.insert(tk.END, parts[0] + 'GitHub: ', 'content')
                help_text.insert(tk.END, parts[1] + '\n', 'link')
            elif line.strip().startswith('•'):
                help_text.insert(tk.END, line + '\n', 'content')
            elif '您的支持是我持续改进的动力' in line:
                help_text.insert(tk.END, line + '\n', 'star')
            else:
                help_text.insert(tk.END, line + '\n', 'content')
        
        help_text.config(state=tk.DISABLED)
        
        # 关闭按钮
        close_button = tk.Button(main_frame, text="关闭", command=help_window.destroy,
                                font=self.button_font, bg="#607D8B", fg="white",
                                padx=30, pady=8, cursor="hand2")
        close_button.pack(pady=(10, 0))
        
        # 居中显示窗口
        help_window.update_idletasks()
        width = help_window.winfo_width()
        height = help_window.winfo_height()
        x = (help_window.winfo_screenwidth() // 2) - (width // 2)
        y = (help_window.winfo_screenheight() // 2) - (height // 2)
        help_window.geometry(f'{width}x{height}+{x}+{y}')


def main():
    """主函数"""
    root = tk.Tk()
    app = SubtitleBurnerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
