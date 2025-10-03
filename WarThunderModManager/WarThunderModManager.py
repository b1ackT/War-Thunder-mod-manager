import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, Toplevel, Canvas, PhotoImage, filedialog
import os
import json
import time
import threading
from selenium import webdriver
from selenium.webdriver.edge.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.edge.options import Options
import requests
from urllib.parse import urlparse, parse_qs
import urllib.request
import shutil
from datetime import datetime
import urllib.request
import zipfile
from PIL import Image, ImageTk

class WarThunderModManager:
    def __init__(self, root):
        self.root = root
        self.root.title("战争雷霆Mod管理器")
        self.root.geometry("1200x700")
        self.root.minsize(1000, 600)
        
        # 设置中文字体支持
        self.style = ttk.Style()
        self.style.configure("Treeview.Heading", font=('SimHei', 10, 'bold'))
        self.style.configure("Treeview", font=('SimHei', 10))
        
        # 创建必要的目录
        self.mods_dir = os.path.join(os.getcwd(), "mods")
        self.mod_data_dir = os.path.join(os.getcwd(), "mod_data")
        self.edgewebdriver_path = os.path.join(os.getcwd(), "edgewebdriver", "msedgedriver.exe")
        
        for dir_path in [self.mods_dir, self.mod_data_dir]:
            if not os.path.exists(dir_path):
                os.makedirs(dir_path)
        
        # 初始化mod数据
        self.mods_data_file = os.path.join(self.mod_data_dir, "mods_data.json")
        self.mods_data = self.load_mods_data()
        
        # 初始化战争雷霆目录配置
        self.config_file = os.path.join(self.mod_data_dir, "config.json")
        self.config = self.load_config()
        
        # 创建主标签页
        self.tab_control = ttk.Notebook(root)
        self.tab_control.pack(expand=1, fill="both", padx=10, pady=10)
        
        # 创建三个标签页
        self.tab_installed = ttk.Frame(self.tab_control)
        self.tab_crawl = ttk.Frame(self.tab_control)
        self.tab_downloaded = ttk.Frame(self.tab_control)
        
        self.tab_control.add(self.tab_installed, text="已下载Mod")
        self.tab_control.add(self.tab_crawl, text="Mod爬取")
        self.tab_control.add(self.tab_downloaded, text="本地Mod")
        
        # 初始化日志文本框
        self.log_text = None
        
        # 初始化各标签页内容
        self.init_crawl_tab()  # 先初始化crawl_tab以确保log_text已创建
        self.init_installed_tab()
        self.init_downloaded_tab()
        
        # 初始化WebDriver变量
        self.driver = None
        self.is_driver_running = False
        
        # 导入必要的模块
        import shutil
        self.shutil = shutil
        
        import zipfile
        self.zipfile = zipfile
        
    def load_mods_data(self):
        if os.path.exists(self.mods_data_file):
            try:
                with open(self.mods_data_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                return {}
        else:
            return {}
            
    def load_config(self):
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                return {}
        else:
            return {
                "war_thunder_path": "",
                "installed_mods": {}
            }
            
    def save_config(self):
        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump(self.config, f, ensure_ascii=False, indent=4)
    
    def save_mods_data(self):
        with open(self.mods_data_file, "w", encoding="utf-8") as f:
            json.dump(self.mods_data, f, ensure_ascii=False, indent=4)
    
    def init_installed_tab(self):
        # 已下载Mod标签页内容
        frame = ttk.Frame(self.tab_installed)
        frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # 创建搜索框
        search_frame = ttk.Frame(frame)
        search_frame.pack(fill="x", padx=5, pady=5)
        
        ttk.Label(search_frame, text="搜索Mod:", font=('SimHei', 10)).pack(side="left", padx=5)
        self.search_var_installed = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var_installed, width=30)
        search_entry.pack(side="left", padx=5, fill="x", expand=True)
        search_entry.bind("<KeyRelease>", self.search_installed_mods)
        
        # 创建刷新按钮
        ttk.Button(search_frame, text="刷新", command=self.refresh_installed_mods).pack(side="right", padx=5)
        
        # 创建树状视图
        # 添加path列用于显示Mod路径，调整列顺序优先显示tag和预览图
        columns = ("id", "type", "tags", "name", "author", "downloaded", "installed", "path", "preview", "actions")
        self.tree_installed = ttk.Treeview(frame, columns=columns, show="headings")
        
        # 设置列宽和标题
        self.tree_installed.heading("id", text="ID")
        self.tree_installed.heading("type", text="类型")
        self.tree_installed.heading("tags", text="标签")  # 添加标签列
        self.tree_installed.heading("name", text="名称")
        self.tree_installed.heading("author", text="作者")
        self.tree_installed.heading("downloaded", text="已下载")
        self.tree_installed.heading("installed", text="已安装")
        self.tree_installed.heading("path", text="Mod路径")
        self.tree_installed.heading("preview", text="预览图")  # 添加预览图列
        self.tree_installed.heading("actions", text="操作")
        
        self.tree_installed.column("id", width=80, anchor="center")
        self.tree_installed.column("type", width=80, anchor="center")
        self.tree_installed.column("tags", width=150, anchor="center")  # 设置标签列宽
        self.tree_installed.column("name", width=250, anchor="w")
        self.tree_installed.column("author", width=120, anchor="center")
        self.tree_installed.column("downloaded", width=80, anchor="center")
        self.tree_installed.column("installed", width=80, anchor="center")
        self.tree_installed.column("path", width=250, anchor="w")
        self.tree_installed.column("preview", width=100, anchor="center")  # 设置预览图列宽
        self.tree_installed.column("actions", width=200, anchor="center")
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.tree_installed.yview)
        self.tree_installed.configure(yscroll=scrollbar.set)
        
        scrollbar.pack(side="right", fill="y")
        self.tree_installed.pack(fill="both", expand=True, padx=5, pady=5)
        
        # 加载已下载的mods
        self.refresh_installed_mods()
        
        # 添加右键菜单支持
        self.tree_installed.bind("<Button-3>", self.show_context_menu)
        
        # 绑定渲染事件用于显示预览图
        self.tree_installed.bind('<Configure>', self.reset_preview_images)
        self.tree_installed.bind('<<TreeviewSelect>>', self.reset_preview_images)
        self.tree_installed.bind('<Motion>', self.on_mouse_motion)
        self.tree_installed.bind('<Button-1>', self.on_cell_click)
        self.tree_installed.bind('<Button-1>', self.on_action_button_click, add='+')
        self.preview_images = {}
        self.last_item = None
    
    def init_crawl_tab(self):
        # Mod爬取标签页内容
        frame = ttk.Frame(self.tab_crawl)
        frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # 创建按钮区域
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill="x", padx=5, pady=5)
        
        ttk.Button(btn_frame, text="打开涂装网站", command=self.open_camouflages_site).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="打开瞄准镜网站", command=self.open_sights_site).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="打开音效网站", command=self.open_sounds_site).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="关闭浏览器", command=self.close_browser).pack(side="right", padx=5)
        
        # 状态显示
        self.status_var = tk.StringVar(value="准备就绪")
        ttk.Label(frame, textvariable=self.status_var, font=('SimHei', 10), foreground="blue").pack(pady=5)
        
        # 创建日志区域
        log_frame = ttk.LabelFrame(frame, text="操作日志")
        log_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, font=('SimHei', 10))
        self.log_text.pack(fill="both", expand=True, padx=5, pady=5)
        self.log_text.config(state=tk.DISABLED)
    
    def init_downloaded_tab(self):
        # 本地Mod标签页内容
        frame = ttk.Frame(self.tab_downloaded)
        frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # 战争雷霆目录配置区域
        config_frame = ttk.LabelFrame(frame, text="战争雷霆目录配置")
        config_frame.pack(fill="x", padx=5, pady=5)
        
        path_frame = ttk.Frame(config_frame)
        path_frame.pack(fill="x", padx=10, pady=10)
        
        ttk.Label(path_frame, text="战争雷霆安装目录:", font=('SimHei', 10)).pack(side="left", padx=5)
        
        self.war_thunder_path_var = tk.StringVar(value=self.config.get("war_thunder_path", ""))
        path_entry = ttk.Entry(path_frame, textvariable=self.war_thunder_path_var, width=60)
        path_entry.pack(side="left", padx=5, fill="x", expand=True)
        
        ttk.Button(path_frame, text="浏览", command=self.browse_war_thunder_path).pack(side="right", padx=5)
        ttk.Button(path_frame, text="保存配置", command=self.save_war_thunder_path).pack(side="right", padx=5)
        
        # 安装目录信息显示
        info_frame = ttk.LabelFrame(frame, text="Mod安装目录信息")
        info_frame.pack(fill="x", padx=5, pady=5)
        
        self.skins_dir_var = tk.StringVar(value="未设置")
        self.sights_dir_var = tk.StringVar(value="未设置")
        self.sound_dir_var = tk.StringVar(value="未设置")
        
        ttk.Label(info_frame, text="涂装Mod目录:", font=('SimHei', 10)).grid(row=0, column=0, sticky="w", padx=10, pady=5)
        ttk.Label(info_frame, textvariable=self.skins_dir_var, font=('SimHei', 10)).grid(row=0, column=1, sticky="w", padx=10, pady=5)
        
        ttk.Label(info_frame, text="准心Mod目录:", font=('SimHei', 10)).grid(row=1, column=0, sticky="w", padx=10, pady=5)
        ttk.Label(info_frame, textvariable=self.sights_dir_var, font=('SimHei', 10)).grid(row=1, column=1, sticky="w", padx=10, pady=5)
        
        ttk.Label(info_frame, text="声音Mod目录:", font=('SimHei', 10)).grid(row=2, column=0, sticky="w", padx=10, pady=5)
        ttk.Label(info_frame, textvariable=self.sound_dir_var, font=('SimHei', 10)).grid(row=2, column=1, sticky="w", padx=10, pady=5)
        
        # 刷新安装目录信息
        self.update_install_dir_info()
        
        # 已安装Mod列表
        installed_frame = ttk.LabelFrame(frame, text="已安装Mod列表")
        installed_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        columns = ("id", "name", "type", "installed")
        self.tree_local = ttk.Treeview(installed_frame, columns=columns, show="headings")
        
        self.tree_local.heading("id", text="ID")
        self.tree_local.heading("name", text="名称")
        self.tree_local.heading("type", text="类型")
        self.tree_local.heading("installed", text="安装状态")
        
        self.tree_local.column("id", width=80, anchor="center")
        self.tree_local.column("name", width=300, anchor="w")
        self.tree_local.column("type", width=100, anchor="center")
        self.tree_local.column("installed", width=100, anchor="center")
        
        scrollbar = ttk.Scrollbar(installed_frame, orient="vertical", command=self.tree_local.yview)
        self.tree_local.configure(yscroll=scrollbar.set)
        
        scrollbar.pack(side="right", fill="y")
        self.tree_local.pack(fill="both", expand=True, padx=5, pady=5)
        
        # 刷新已安装Mod列表
        self.refresh_local_mods_list()
    
    def log_message(self, message):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, log_entry)
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def open_browser(self, url):
        if self.is_driver_running:
            messagebox.showinfo("提示", "浏览器已经在运行中")
            return
        
        try:
            # 设置Edge浏览器选项
            edge_options = Options()
            edge_options.add_argument("--start-maximized")  # 最大化窗口
            
            # 初始化WebDriver
            service = Service(self.edgewebdriver_path)
            self.driver = webdriver.Edge(service=service, options=edge_options)
            self.is_driver_running = True
            
            # 打开指定URL
            self.driver.get(url)
            self.status_var.set(f"浏览器已打开: {url}")
            self.log_message(f"已打开浏览器并访问: {url}")
            
            # 启动监听线程
            self.listener_thread = threading.Thread(target=self.listen_for_post_urls)
            self.listener_thread.daemon = True
            self.listener_thread.start()
            
        except Exception as e:
            self.log_message(f"打开浏览器时出错: {str(e)}")
            messagebox.showerror("错误", f"打开浏览器时出错: {str(e)}")
    
    def open_camouflages_site(self):
        self.open_browser("https://live.warthunder.com/feed/camouflages/")
    
    def open_sights_site(self):
        self.open_browser("https://live.warthunder.com/feed/sights/")
    
    def open_sounds_site(self):
        self.open_browser("https://live.warthunder.com/feed/sounds/")
    
    def close_browser(self):
        if self.driver and self.is_driver_running:
            try:
                self.driver.quit()
                self.is_driver_running = False
                self.status_var.set("浏览器已关闭")
                self.log_message("已关闭浏览器")
            except Exception as e:
                self.log_message(f"关闭浏览器时出错: {str(e)}")
        else:
            self.log_message("浏览器未运行")
    
    def listen_for_post_urls(self):
        last_url = ""
        while self.is_driver_running:
            try:
                current_url = self.driver.current_url
                if current_url != last_url and "live.warthunder.com/post/" in current_url:
                    last_url = current_url
                    self.log_message(f"检测到Post页面: {current_url}")
                    # 在主线程中处理Mod数据抓取
                    self.root.after(0, lambda url=current_url: self.fetch_mod_data(url))
                time.sleep(1)  # 每秒检查一次URL变化
            except Exception as e:
                self.log_message(f"监听URL时出错: {str(e)}")
                time.sleep(2)
    
    def fetch_mod_data(self, url):
        try:
            # 从URL解析Post ID
            parsed_url = urlparse(url)
            path_parts = parsed_url.path.split('/')
            post_id = None
            for part in path_parts:
                if part.isdigit():
                    post_id = part
                    break
            
            if not post_id:
                self.log_message("无法从URL中解析Post ID")
                return
            
            self.log_message(f"开始抓取Post {post_id} 的数据")
            
            # 检查页面是否存在
            page_source = self.driver.page_source
            if "Item not found" in page_source or "找不到项目" in page_source:
                self.log_message(f"项目不存在: Post {post_id}")
                return
            
            # 使用Selenium获取页面数据
            title = self.driver.title
            
            # 从页面的short_info类的category元素获取Mod类型
            mod_type = "未知"
            try:
                category_element = self.driver.find_element(By.CSS_SELECTOR, ".short_info .category")
                category_text = category_element.text.lower() if category_element else ""
                
                # 根据category文本确定mod类型
                if "camouflage" in category_text:
                    mod_type = "涂装"
                elif "sight" in category_text:
                    mod_type = "瞄准镜"
                elif "sound" in category_text:
                    mod_type = "音效"
                self.log_message(f"从category获取的Mod类型: {mod_type}")
            except Exception as e:
                # 如果从category获取失败，回退到URL判断
                self.log_message(f"无法从category获取Mod类型，使用URL判断: {str(e)}")
                if "camouflages" in url or "/feed/camouflages/" in page_source:
                    mod_type = "涂装"
                elif "sights" in url or "/feed/sights/" in page_source:
                    mod_type = "瞄准镜"
                elif "sounds" in url or "/feed/sounds/" in page_source:
                    mod_type = "音效"
            
            # 获取作者信息
            try:
                author_element = self.driver.find_element(By.CSS_SELECTOR, ".nickname")
                author = author_element.text if author_element else "未知"
            except:
                author = "未知"
            
            # 获取描述信息
            try:
                description_element = self.driver.find_element(By.CSS_SELECTOR, ".description")
                description = description_element.text if description_element else ""
            except:
                description = ""
            
            # 获取图片URL
            try:
                image_element = self.driver.find_element(By.CSS_SELECTOR, ".post_content img")
                image_url = image_element.get_attribute("src") if image_element else ""
            except:
                image_url = ""
            
            # 获取下载链接
            try:
                download_element = self.driver.find_element(By.CSS_SELECTOR, ".downloads.button_item")
                download_url = download_element.get_attribute("href") if download_element else ""
            except:
                download_url = ""
            
            # 获取标签
            tags = []
            try:
                tag_elements = self.driver.find_elements(By.CSS_SELECTOR, ".WTL-Embed-Hashtag")
                for tag_element in tag_elements:
                    tag_text = tag_element.text.strip()
                    if tag_text.startswith("#"):
                        tags.append(tag_text[1:])  # 移除#号
            except:
                tags = []
            
            # 保存Mod数据
            mod_data = {
                "id": post_id,
                "type": mod_type,
                "name": title.replace("WT Live // ", ""),
                "author": author,
                "description": description,
                "image_url": image_url,
                "download_url": download_url,
                "tags": tags,
                "downloaded": False,
                "installed": False,
                "download_path": "",
                "added_time": datetime.now().isoformat()
            }
            
            self.mods_data[post_id] = mod_data
            self.save_mods_data()
            
            self.log_message(f"成功抓取Mod数据: {mod_data['name']}")
            self.refresh_installed_mods()
            
            # 询问用户是否下载
            if messagebox.askyesno("下载确认", f"是否下载Mod: {mod_data['name']}?"):
                self.download_mod(post_id)
                
        except Exception as e:
            self.log_message(f"抓取Mod数据时出错: {str(e)}")
    
    def delete_mod(self, mod_id):
        if mod_id not in self.mods_data:
            messagebox.showinfo("提示", "Mod不存在")
            return
        
        mod_data = self.mods_data[mod_id]
        
        if messagebox.askyesno("确认删除", f"确定要删除Mod '{mod_data.get('name', '未知')}' 吗？\n\n注意：这将同时删除本地文件和记录。"):
            try:
                # 删除本地文件
                mod_dir = os.path.join(self.mods_dir, mod_id)
                if os.path.exists(mod_dir):
                    shutil.rmtree(mod_dir)
                    if hasattr(self, 'log_text') and self.log_text is not None:
                        self.log_message(f"已删除Mod文件: {mod_dir}")
                
                # 删除记录
                del self.mods_data[mod_id]
                self.save_mods_data()
                self.refresh_installed_mods()
                if hasattr(self, 'log_text') and self.log_text is not None:
                    self.log_message(f"已删除Mod记录: {mod_data.get('name', '未知')}")
                
            except Exception as e:
                if hasattr(self, 'log_text') and self.log_text is not None:
                    self.log_message(f"删除Mod时出错: {str(e)}")
                messagebox.showerror("错误", f"删除Mod时出错: {str(e)}")
    
    def download_mod(self, mod_id):
        try:
            if mod_id not in self.mods_data:
                messagebox.showerror("错误", "Mod ID不存在")
                return
            
            mod_data = self.mods_data[mod_id]
            mod_dir = os.path.join(self.mods_dir, mod_id)
            
            # 创建mod目录
            if not os.path.exists(mod_dir):
                os.makedirs(mod_dir)
            
            # 获取下载URL
            download_url = mod_data.get('download_url', f"https://live.warthunder.com/post/{mod_id}/download")
            download_file_name = f"{mod_id}.zip"
            file_path = os.path.join(mod_dir, download_file_name)
            
            # 下载预览图
            if 'image_url' in mod_data:
                image_url = mod_data['image_url']
                image_file_name = f"preview_{mod_id}.jpg"
                image_path = os.path.join(mod_dir, image_file_name)
                try:
                    start_time_img = time.time()
                    urllib.request.urlretrieve(image_url, image_path)
                    end_time_img = time.time()
                    image_size = os.path.getsize(image_path) / 1024  # KB
                    self.log_message(f"预览图下载完成: {image_file_name}")
                    self.log_message(f"预览图大小: {image_size:.2f} KB")
                    self.log_message(f"预览图下载用时: {end_time_img - start_time_img:.2f} 秒")
                    # 保存预览图路径
                    mod_data['preview_path'] = image_path
                except Exception as img_error:
                    self.log_message(f"预览图下载失败: {str(img_error)}")
            
            # 开始下载mod文件
            try:
                start_time = time.time()
                self.log_message(f"开始下载Mod文件: {download_file_name}")
                self.log_message(f"下载链接: {download_url}")
                
                # 使用urllib.request下载文件
                urllib.request.urlretrieve(download_url, file_path)
                
                end_time = time.time()
                
                file_size = os.path.getsize(file_path) / 1024 / 1024  # MB
                self.log_message(f"文件下载完成: {download_file_name}")
                self.log_message(f"文件大小: {file_size:.2f} MB")
                self.log_message(f"下载用时: {end_time - start_time:.2f} 秒")
                
                # 自动解压mod文件
                try:
                    self.log_message(f"开始解压Mod文件: {download_file_name}")
                    extract_start_time = time.time()
                    
                    # 解压到当前目录
                    with zipfile.ZipFile(file_path, 'r') as zip_ref:
                        zip_ref.extractall(mod_dir)
                    
                    extract_end_time = time.time()
                    self.log_message(f"解压完成，用时: {extract_end_time - extract_start_time:.2f} 秒")
                    
                    # 删除压缩包文件
                    os.remove(file_path)
                    self.log_message(f"已删除压缩包文件: {download_file_name}")
                except Exception as zip_error:
                    self.log_message(f"解压失败: {str(zip_error)}")
            except Exception as e:
                # 如果下载失败，创建README文件
                self.log_message(f"下载失败: {str(e)}")
                sample_file_path = os.path.join(mod_dir, "README.txt")
                with open(sample_file_path, 'w', encoding='utf-8') as f:
                    f.write(f"Mod ID: {mod_id}\n")
                    f.write(f"Mod名称: {mod_data.get('name', '未知')}\n")
                    f.write(f"作者: {mod_data.get('author', '未知')}\n")
                    f.write("\nMod下载信息:\n")
                    f.write(f"下载链接: {download_url}\n")
                    f.write(f"\n下载过程中遇到问题: {str(e)}\n")
                    f.write("请手动访问上述链接下载Mod文件。\n")
                
            if hasattr(self, 'log_text') and self.log_text is not None:
                self.log_message(f"开始获取Mod: {mod_data.get('name', '未知')}")
            
            # 更新mod数据
            mod_data["downloaded"] = True
            mod_data["download_path"] = mod_dir
            self.save_mods_data()
            self.refresh_installed_mods()
            
            # 显示成功提示
            messagebox.showinfo("成功", f"Mod '{mod_data.get('name', '未知')}' 获取成功")
                
        except Exception as e:
            if hasattr(self, 'log_text') and self.log_text is not None:
                self.log_message(f"获取Mod时出错: {str(e)}")
            messagebox.showerror("错误", f"获取Mod时出错: {str(e)}")
    
    def refresh_installed_mods(self):
        # 清空树状视图
        for item in self.tree_installed.get_children():
            self.tree_installed.delete(item)
        
        # 搜索过滤
        search_text = self.search_var_installed.get().lower()
        
        # 分离已安装和未安装的mod
        installed_mods = []
        uninstalled_mods = []
        
        for mod_id, mod_data in self.mods_data.items():
            try:
                # 验证数据有效性
                if not isinstance(mod_data, dict) or not mod_id:
                    if hasattr(self, 'log_text') and self.log_text is not None:
                        self.log_message(f"无效的Mod数据: {mod_id}")
                    continue
                
                # 应用搜索过滤
                if search_text and not any(search_text in str(value).lower() for value in mod_data.values()):
                    continue
                
                # 获取mod信息
                mod_type = mod_data.get("type", "未知")
                mod_name = mod_data.get("name", "未知")
                mod_author = mod_data.get("author", "未知")
                
                # 获取标签信息
                mod_tags = ", ".join(mod_data.get("tags", [])) if "tags" in mod_data else "无"
                
                # 检查是否已下载
                is_downloaded = "是" if os.path.exists(os.path.join(self.mods_dir, mod_id)) else "否"
                
                # 检查是否已安装
                is_installed = "是" if mod_data.get("installed", False) else "否"
                
                # 获取Mod路径
                mod_path = mod_data.get("download_path", "") if is_downloaded else ""
                
                # 获取预览图路径或状态
                preview_info = mod_data.get("preview_path") if mod_data.get("preview_path") and os.path.exists(mod_data.get("preview_path")) else "无"
                
                # 根据安装状态分类
                if is_installed == "是":
                    installed_mods.append((mod_id, mod_data, mod_type, mod_name, mod_author, mod_tags, is_downloaded, is_installed, mod_path, preview_info))
                else:
                    uninstalled_mods.append((mod_id, mod_data, mod_type, mod_name, mod_author, mod_tags, is_downloaded, is_installed, mod_path, preview_info))
                
            except Exception as e:
                if hasattr(self, 'log_text') and self.log_text is not None:
                    self.log_message(f"更新Mod列表时出错: {str(e)}")
                continue
        
        # 先添加已安装的mod
        has_installed_mods = False
        for mod_id, mod_data, mod_type, mod_name, mod_author, mod_tags, is_downloaded, is_installed, mod_path, preview_info in installed_mods:
            has_installed_mods = True
            # 已安装的mod显示"卸载"按钮
            action_text = "▼ 卸载"
            self.tree_installed.insert("", "end", iid="#" + mod_id, 
                                     values=(mod_id, mod_type, mod_tags, mod_name, mod_author, is_downloaded, is_installed, mod_path, preview_info, action_text))
        
        # 添加分割线（如果同时有已安装和未安装的mod）
        if has_installed_mods and uninstalled_mods:
            self.tree_installed.insert("", "end", iid="separator", 
                                     values=("", "", "", "------------------ 分割线 ------------------", "", "", "", "", "", ""))
        
        # 再添加未安装的mod
        for mod_id, mod_data, mod_type, mod_name, mod_author, mod_tags, is_downloaded, is_installed, mod_path, preview_info in uninstalled_mods:
            # 未安装的mod显示"安装"按钮
            action_text = "▲ 安装"
            self.tree_installed.insert("", "end", iid="#" + mod_id, 
                                     values=(mod_id, mod_type, mod_tags, mod_name, mod_author, is_downloaded, is_installed, mod_path, preview_info, action_text))
    
    def reset_preview_images(self, event=None):
        """重置所有预览图像，在需要时重新绘制"""
        for item in list(self.preview_images.keys()):
            # 获取当前标签，如果是字符串则转换为元组
            current_tags = self.tree_installed.item(item, 'tags')
            if isinstance(current_tags, str):
                current_tags = (current_tags,)
            # 添加新标签
            self.tree_installed.item(item, tags=current_tags + ('preview_drawn',))
        self.preview_images.clear()
    
    def on_cell_click(self, event):
        """处理单元格点击事件，用于预览图点击显示大图"""
        region = self.tree_installed.identify_region(event.x, event.y)
        if region == 'cell':
            item = self.tree_installed.identify_row(event.y)
            column = self.tree_installed.identify_column(event.x)
            if column == '#9' and item:
                # 获取预览图路径
                preview_info = self.tree_installed.item(item, 'values')[8]
                if preview_info != '无' and os.path.exists(preview_info):
                    self.show_large_preview(preview_info)
    
    def on_action_button_click(self, event):
        """处理操作按钮点击事件，用于安装/卸载mod"""
        region = self.tree_installed.identify_region(event.x, event.y)
        if region == 'cell':
            item = self.tree_installed.identify_row(event.y)
            column = self.tree_installed.identify_column(event.x)
            if column == '#10' and item and item != 'separator':  # 操作列且不是分割线
                mod_id = item[1:]  # 去掉#前缀
                if mod_id in self.mods_data:
                    # 调用现有的toggle_mod_install方法处理安装/卸载
                    self.toggle_mod_install(mod_id)
    
    def show_large_preview(self, image_path):
        """显示大图预览"""
        try:
            # 创建新窗口显示大图
            preview_window = Toplevel(self.root)
            preview_window.title("预览图")
            preview_window.geometry("800x600")
            
            # 打开图片
            image = Image.open(image_path)
            
            # 调整图片大小以适应窗口，保持原始比例
            max_width, max_height = 750, 550
            image.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
            
            # 转换为Tkinter可用的图片格式
            photo = ImageTk.PhotoImage(image)
            
            # 创建标签显示图片
            label = ttk.Label(preview_window, image=photo)
            label.image = photo  # 保存引用
            label.pack(fill="both", expand=True, padx=10, pady=10)
            
            # 添加关闭按钮
            ttk.Button(preview_window, text="关闭", command=preview_window.destroy).pack(pady=10)
        except Exception as e:
            if hasattr(self, 'log_text') and self.log_text is not None:
                self.log_message(f"显示大图预览出错: {str(e)}")
            messagebox.showerror("错误", f"显示预览图时出错: {str(e)}")
    
    def on_mouse_motion(self, event):
        """处理鼠标移动事件，显示预览图"""
        region = self.tree_installed.identify_region(event.x, event.y)
        if region == 'cell':
            item = self.tree_installed.identify_row(event.y)
            column = self.tree_installed.identify_column(event.x)
            if column == '#9' and item:
                if item != self.last_item:
                    self.last_item = item
                    self.render_preview_image(item)
            else:
                self.last_item = None
    
    def render_preview_image(self, item):
        """渲染预览图到树状视图单元格"""
        # 检查是否已经绘制过预览图
        if item in self.preview_images or 'preview_drawn' in self.tree_installed.item(item, 'tags'):
            return
        
        try:
            # 获取预览图路径
            preview_info = self.tree_installed.item(item, 'values')[8]
            if preview_info == '无' or not os.path.exists(preview_info):
                return
            
            # 尝试打开图片
            image = Image.open(preview_info)
            # 调整图片大小以适应单元格
            width, height = 80, 60
            image.thumbnail((width, height), Image.Resampling.LANCZOS)
            
            # 转换为Tkinter可用的图片格式
            photo = ImageTk.PhotoImage(image)
            
            # 保存对图片的引用，防止被垃圾回收
            self.preview_images[item] = photo
            
            # 获取单元格位置
            x, y, w, h = self.tree_installed.bbox(item, '#9')
            if x and y and w and h:
                # 创建画布来显示图片
                canvas = Canvas(self.tree_installed, width=w, height=h, highlightthickness=0, bg=self.tree_installed['background'])
                canvas.create_image(w//2, h//2, image=photo)
                canvas.place(x=x, y=y)
        except Exception as e:
            if hasattr(self, 'log_text') and self.log_text is not None:
                self.log_message(f"渲染预览图出错: {str(e)}")
    
    def show_context_menu(self, event):
        # 检查点击位置是否在单元格上
        region = self.tree_installed.identify_region(event.x, event.y)
        if region == "cell" or region == "heading" or region == "tree":
            item = self.tree_installed.identify_row(event.y)
            if item:
                mod_id = item[1:]  # 去掉#前缀
                
                # 创建右键菜单，使用self.root作为master
                context_menu = tk.Menu(self.root, tearoff=0)
                
                # 添加菜单项
                # 检查是否已下载
                is_downloaded = os.path.exists(os.path.join(self.mods_dir, mod_id))
                is_installed = mod_id in self.mods_data and self.mods_data[mod_id].get("installed", False)
                
                if not is_downloaded:
                    context_menu.add_command(label="获取Mod", command=lambda: self.download_mod(mod_id))
                else:
                    install_text = "卸载Mod" if is_installed else "安装Mod"
                    context_menu.add_command(label=install_text, command=lambda: self.toggle_mod_install(mod_id))
                    context_menu.add_command(label="删除Mod", command=lambda: self.delete_mod(mod_id))
                    # 添加查看Mod路径选项
                    context_menu.add_command(label="查看Mod路径", command=lambda: self.view_mod_path(mod_id))
                
                context_menu.add_separator()
                context_menu.add_command(label="查看详情", command=lambda: self.show_mod_details(mod_id))
                
                # 显示菜单
                context_menu.post(event.x_root, event.y_root)
    
    def view_mod_path(self, mod_id):
        # 查看Mod路径的实现
        if mod_id in self.mods_data:
            mod_data = self.mods_data[mod_id]
            mod_path = mod_data.get("download_path", "")
            
            if mod_path and os.path.exists(mod_path):
                # 显示路径并提供打开文件夹的选项
                result = messagebox.askyesno("Mod路径", f"Mod路径: {mod_path}\n\n是否打开文件夹？")
                if result:
                    try:
                        # 在Windows上打开文件夹
                        os.startfile(mod_path)
                    except Exception as e:
                        self.log_message(f"打开文件夹时出错: {str(e)}")
                        messagebox.showerror("错误", f"无法打开文件夹: {str(e)}")
            else:
                messagebox.showinfo("Mod路径", "未找到有效的Mod路径")
        else:
            messagebox.showerror("错误", f"找不到Mod: {mod_id}")
    
    def view_mod_details(self, mod_id):
        # 查看Mod详情的实现
        if mod_id in self.mods_data:
            mod_data = self.mods_data[mod_id]
            details = f"Mod ID: {mod_id}\n"
            details += f"名称: {mod_data.get('name', '未知')}\n"
            details += f"类型: {mod_data.get('type', '未知')}\n"
            details += f"作者: {mod_data.get('author', '未知')}\n"
            details += f"描述: {mod_data.get('description', '无')[:100]}...\n" if mod_data.get('description') else "描述: 无\n"
            details += f"下载链接: {mod_data.get('download_url', '无')}\n"
            
            messagebox.showinfo("Mod详情", details)
        else:
            messagebox.showerror("错误", f"找不到Mod: {mod_id}")
    
    def search_installed_mods(self, event=None):
        self.refresh_installed_mods()
    
    def toggle_mod_install(self, mod_id):
        if mod_id not in self.mods_data:
            messagebox.showinfo("提示", "Mod不存在")
            return
        
        # 安装/卸载逻辑
        mod_data = self.mods_data[mod_id]
        
        # 检查是否已下载
        if not os.path.exists(os.path.join(self.mods_dir, mod_id)):
            messagebox.showinfo("提示", "请先下载Mod")
            return
        
        is_installed = mod_data.get("installed", False)
        
        if is_installed:
            # 卸载Mod
            if messagebox.askyesno("确认", f"确定要卸载Mod '{mod_data.get('name', '未知')}'吗？"):
                try:
                    # 获取mod类型并进行转换，应用与安装相同的逻辑
                    raw_mod_type = mod_data.get('type', '')
                    # 类型映射表：中文和英文到统一标识符
                    type_mapping = {
                        '涂装': 'userskin',
                        '瞄准镜': 'usersight',
                        '音效': 'sound',
                        'Camouflage': 'userskin',
                        'Sight': 'usersight',
                        'Sound': 'sound'
                    }
                    # 获取转换后的类型
                    mod_type = type_mapping.get(raw_mod_type, raw_mod_type.lower())
                    
                    if mod_type == 'userskin':
                        self.uninstall_skin_mod(mod_id, mod_data)
                    elif mod_type == 'usersight':
                        self.uninstall_sight_mod(mod_id, mod_data)
                    elif mod_type == 'sound':
                        self.uninstall_sound_mod(mod_id, mod_data)
                    
                    mod_data["installed"] = False
                    self.save_mods_data()
                    self.log_message(f"已卸载Mod: {mod_data.get('name', '未知')}")
                    
                    # 更新已安装Mod记录
                    if mod_id in self.config.get('installed_mods', {}):
                        del self.config['installed_mods'][mod_id]
                        self.save_config()
                    
                    self.refresh_installed_mods()
                    self.refresh_local_mods_list()
                except Exception as e:
                    self.log_message(f"卸载Mod失败: {str(e)}")
                    messagebox.showerror("错误", f"卸载Mod时出错: {str(e)}")
        else:
            # 安装Mod
            if messagebox.askyesno("确认", f"确定要安装Mod '{mod_data.get('name', '未知')}'吗？"):
                try:
                    # 检查战争雷霆目录是否设置
                    if not self.config.get('war_thunder_path'):
                        messagebox.showinfo("提示", "请先设置战争雷霆安装目录")
                        return
                    
                    # 获取mod类型，中文类型不进行大小写转换
                    raw_mod_type = mod_data.get('type', '')
                    # 类型映射表：中文和英文到统一标识符
                    type_mapping = {
                        '涂装': 'userskin',
                        '瞄准镜': 'usersight',
                        '音效': 'sound',
                        'Camouflage': 'userskin',
                        'Sight': 'usersight',
                        'Sound': 'sound'
                    }
                    # 获取转换后的类型，如果没有匹配则使用原始类型（转为小写）
                    mod_type = type_mapping.get(raw_mod_type, raw_mod_type.lower())
                    
                    mod_path = os.path.join(self.mods_dir, mod_id)
                    
                    # 验证Mod文件结构
                    is_valid, valid_mod_path = self.validate_mod_structure(mod_type, mod_path)
                    if not is_valid:
                        messagebox.showerror("验证失败", f"Mod文件结构不符合{raw_mod_type}类型要求")
                        return
                    
                    # 执行安装
                    installed_files = []
                    if mod_type == 'userskin':
                        installed_files = self.install_skin_mod(mod_id, mod_data, valid_mod_path)
                    elif mod_type == 'usersight':
                        installed_files = self.install_sight_mod(mod_id, mod_data, valid_mod_path)
                    elif mod_type == 'sound':
                        installed_files = self.install_sound_mod(mod_id, mod_data, valid_mod_path)
                    else:
                        messagebox.showerror("错误", f"不支持的Mod类型: {mod_type}")
                        return
                    
                    # 记录安装信息
                    mod_data["installed"] = True
                    mod_data["installed_files"] = installed_files
                    self.save_mods_data()
                    
                    # 记录到配置中
                    if 'installed_mods' not in self.config:
                        self.config['installed_mods'] = {}
                    self.config['installed_mods'][mod_id] = {
                        'name': mod_data.get('name', '未知'),
                        'type': mod_type,
                        'installed_files': installed_files,
                        'install_time': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    }
                    self.save_config()
                    
                    self.log_message(f"已安装Mod: {mod_data.get('name', '未知')}")
                    self.refresh_installed_mods()
                    self.refresh_local_mods_list()
                except Exception as e:
                    self.log_message(f"安装Mod失败: {str(e)}")
                    messagebox.showerror("错误", f"安装Mod时出错: {str(e)}")
                    # 回滚安装状态
                    mod_data["installed"] = False
                    self.save_mods_data()
    
    def show_mod_details(self, mod_id):
        if mod_id not in self.mods_data:
            messagebox.showinfo("提示", "Mod不存在")
            return
        
        mod_data = self.mods_data[mod_id]
        
        # 创建详情窗口
        detail_window = tk.Toplevel(self.root)
        detail_window.title(f"Mod详情 - {mod_data.get('name', '未知')}")
        detail_window.geometry("600x400")
        
        # 创建滚动文本框
        text_area = scrolledtext.ScrolledText(detail_window, wrap=tk.WORD, font=('SimHei', 10))
        text_area.pack(fill="both", expand=True, padx=10, pady=10)
        
        # 添加详情内容
        text_area.insert(tk.END, f"ID: {mod_id}\n")
        text_area.insert(tk.END, f"类型: {mod_data.get('type', '未知')}\n")
        text_area.insert(tk.END, f"名称: {mod_data.get('name', '未知')}\n")
        text_area.insert(tk.END, f"作者: {mod_data.get('author', '未知')}\n")
        text_area.insert(tk.END, f"已下载: {'是' if os.path.exists(os.path.join(self.mods_dir, mod_id)) else '否'}\n")
        text_area.insert(tk.END, f"已安装: {'是' if mod_data.get('installed', False) else '否'}\n")
        text_area.insert(tk.END, f"下载链接: {mod_data.get('download_url', '无')}\n\n")
        text_area.insert(tk.END, f"标签: {', '.join(mod_data.get('tags', []))}\n\n")
        text_area.insert(tk.END, f"描述:\n{mod_data.get('description', '无')}\n")
        
        text_area.config(state=tk.DISABLED)
        
    # 战争雷霆目录配置相关方法
    def browse_war_thunder_path(self):
        path = filedialog.askdirectory(title="选择战争雷霆安装目录")
        if path:
            self.war_thunder_path_var.set(path)
            
    def save_war_thunder_path(self):
        war_thunder_path = self.war_thunder_path_var.get()
        if not war_thunder_path or not os.path.exists(war_thunder_path):
            messagebox.showerror("错误", "请选择有效的战争雷霆安装目录")
            return
        
        self.config['war_thunder_path'] = war_thunder_path
        self.save_config()
        self.update_install_dir_info()
        messagebox.showinfo("成功", "战争雷霆目录配置已保存")
        
    def update_install_dir_info(self):
        war_thunder_path = self.config.get('war_thunder_path', '')
        if war_thunder_path:
            skins_dir = os.path.join(war_thunder_path, "UserSkins")
            sights_dir = os.path.join(war_thunder_path, "UserSights")
            sound_dir = os.path.join(war_thunder_path, "sound", "mod")
            
            self.skins_dir_var.set(skins_dir)
            self.sights_dir_var.set(sights_dir)
            self.sound_dir_var.set(sound_dir)
            
            # 创建必要的目录
            for dir_path in [skins_dir, sights_dir, sound_dir]:
                if not os.path.exists(dir_path):
                    try:
                        os.makedirs(dir_path)
                    except Exception as e:
                        self.log_message(f"创建目录失败: {dir_path}, 错误: {str(e)}")
        else:
            self.skins_dir_var.set("未设置")
            self.sights_dir_var.set("未设置")
            self.sound_dir_var.set("未设置")
            
    # Mod验证和安装相关方法
    def validate_mod_structure(self, mod_type, mod_path):
        try:
            if mod_type == 'userskin':
                # 检查涂装Mod是否包含blk文件
                # 先检查当前目录
                if self._check_files_in_dir(mod_path, '.blk'):
                    return (True, mod_path)
                
                # 如果当前目录不符合要求，进入下一级目录检查
                for item in os.listdir(mod_path):
                    sub_dir = os.path.join(mod_path, item)
                    if os.path.isdir(sub_dir) and self._check_files_in_dir(sub_dir, '.blk'):
                        return (True, sub_dir)
                
                return (False, None)
            elif mod_type == 'usersight':
                # 检查准心Mod是否有users/all_tanks目录和blk文件
                # 先检查当前目录结构
                if self._check_sight_mod_structure(mod_path):
                    return (True, mod_path)
                
                # 如果当前目录不符合要求，进入下一级目录检查
                for item in os.listdir(mod_path):
                    sub_dir = os.path.join(mod_path, item)
                    if os.path.isdir(sub_dir) and self._check_sight_mod_structure(sub_dir):
                        return (True, sub_dir)
                
                return (False, None)
            elif mod_type == 'sound':
                # 检查声音Mod是否包含bank文件
                # 先检查当前目录
                if self._check_files_in_dir(mod_path, '.bank'):
                    return (True, mod_path)
                
                # 如果当前目录不符合要求，进入下一级目录检查
                for item in os.listdir(mod_path):
                    sub_dir = os.path.join(mod_path, item)
                    if os.path.isdir(sub_dir) and self._check_files_in_dir(sub_dir, '.bank'):
                        return (True, sub_dir)
                
                return (False, None)
            return (False, None)
        except Exception as e:
            self.log_message(f"验证Mod结构时出错: {str(e)}")
            return (False, None)
            
    def _check_files_in_dir(self, dir_path, extension):
        """检查目录及其子目录中是否包含指定扩展名的文件"""
        for root, dirs, files in os.walk(dir_path):
            for file in files:
                if file.lower().endswith(extension):
                    return True
        return False
        
    def _check_sight_mod_structure(self, dir_path):
        """检查准心Mod是否包含blk文件（不再严格要求目录结构）"""
        # 直接使用_check_files_in_dir方法检查整个目录结构中是否有blk文件
        return self._check_files_in_dir(dir_path, '.blk')
            
    def install_skin_mod(self, mod_id, mod_data, mod_path):
        skins_dir = self.skins_dir_var.get()
        installed_files = []
        
        # 创建Mod文件夹
        mod_name = mod_data.get('name', '未知Mod')
        target_dir = os.path.join(skins_dir, mod_name)
        
        # 如果文件夹已存在，先删除
        if os.path.exists(target_dir):
            self.shutil.rmtree(target_dir)
        
        # 复制Mod文件
        self.shutil.copytree(mod_path, target_dir)
        
        # 记录安装的文件
        for root, dirs, files in os.walk(target_dir):
            for file in files:
                file_path = os.path.join(root, file)
                installed_files.append(os.path.relpath(file_path, skins_dir))
        
        return installed_files
        
    def install_sight_mod(self, mod_id, mod_data, mod_path):
        sights_dir = self.sights_dir_var.get()
        installed_files = []
        
        # 创建目标目录结构: UserSights/user/all_tanks/
        target_dir = os.path.join(sights_dir, 'user', 'all_tanks')
        
        # 确保目标目录存在
        os.makedirs(target_dir, exist_ok=True)
        
        # 遍历源目录，复制所有blk文件到目标目录
        for root, dirs, files in os.walk(mod_path):
            for file in files:
                if file.lower().endswith('.blk'):
                    # 源文件路径
                    src_file = os.path.join(root, file)
                    # 目标文件路径
                    dst_file = os.path.join(target_dir, file)
                    
                    # 如果目标文件已存在，先删除
                    if os.path.exists(dst_file):
                        os.remove(dst_file)
                    
                    # 复制文件
                    self.shutil.copy2(src_file, dst_file)
                    installed_files.append(os.path.relpath(dst_file, sights_dir))
        
        return installed_files
        
    def install_sound_mod(self, mod_id, mod_data, mod_path):
        sound_dir = self.sound_dir_var.get()
        # sound_dir已经包含了mod目录，直接使用即可
        target_dir = sound_dir
        installed_files = []
        
        # 确保sound/mod目录存在
        os.makedirs(target_dir, exist_ok=True)
        
        # 遍历源目录，复制blk文件和bank文件到sound/mod目录
        for root, dirs, files in os.walk(mod_path):
            for file in files:
                if file.lower().endswith('.blk') or file.lower().endswith('.bank'):
                    # 源文件路径
                    src_file = os.path.join(root, file)
                    # 目标文件路径 - 正确复制到sound/mod目录
                    dst_file = os.path.join(target_dir, file)
                    
                    # 如果目标文件已存在，先删除
                    if os.path.exists(dst_file):
                        os.remove(dst_file)
                    
                    # 复制文件
                    self.shutil.copy2(src_file, dst_file)
                    installed_files.append(os.path.relpath(dst_file, sound_dir))
        
        return installed_files
        
    def uninstall_skin_mod(self, mod_id, mod_data):
        skins_dir = self.skins_dir_var.get()
        mod_name = mod_data.get('name', '未知Mod')
        target_dir = os.path.join(skins_dir, mod_name)
        
        if os.path.exists(target_dir):
            self.shutil.rmtree(target_dir)
        
    def uninstall_sight_mod(self, mod_id, mod_data):
        sights_dir = self.sights_dir_var.get()
        target_dir = os.path.join(sights_dir, 'user', 'all_tanks')
        
        # 检查目标目录是否存在
        if not os.path.exists(target_dir):
            return
        
        # 获取Mod关联的文件列表
        mod_files = mod_data.get('installed_files', [])
        
        # 如果有记录的安装文件，只删除这些文件
        if mod_files:
            for file_path in mod_files:
                full_path = os.path.join(sights_dir, file_path)
                if os.path.exists(full_path) and os.path.basename(full_path).lower().endswith('.blk'):
                    try:
                        os.remove(full_path)
                    except Exception as e:
                        self.log_message(f"删除文件 {full_path} 时出错: {str(e)}")
        else:
            # 如果没有记录的安装文件，为了安全起见，不执行批量删除操作
            self.log_message(f"警告: 没有找到Mod {mod_data.get('name', '未知Mod')} 的安装文件记录，无法自动卸载")
        
    def uninstall_sound_mod(self, mod_id, mod_data):
        sound_dir = self.sound_dir_var.get()
        
        # 删除sound/mod目录下的所有文件
        for item in os.listdir(sound_dir):
            item_path = os.path.join(sound_dir, item)
            try:
                if os.path.isfile(item_path):
                    os.unlink(item_path)
                elif os.path.isdir(item_path):
                    self.shutil.rmtree(item_path)
            except Exception as e:
                self.log_message(f"清理声音目录时出错: {str(e)}")
                
    def refresh_local_mods_list(self):
        # 清空当前列表
        for item in self.tree_local.get_children():
            self.tree_local.delete(item)
        
        # 添加已安装的Mod
        installed_mods = self.config.get('installed_mods', {})
        for mod_id, mod_info in installed_mods.items():
            self.tree_local.insert("", "end", values=(mod_id, mod_info.get('name', '未知'), mod_info.get('type', '未知'), "已安装"))

if __name__ == "__main__":
    root = tk.Tk()
    app = WarThunderModManager(root)
    root.mainloop()