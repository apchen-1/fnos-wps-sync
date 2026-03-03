#!/usr/bin/env python3
"""
WPS 云盘同步工具 for fnOS
功能：定时将 WPS 个人版云盘内容同步到 fnOS 本地目录
"""

import os
import json
import time
from pathlib import Path
from datetime import datetime, timedelta
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class WPSCloudSync:
    """WPS 云盘同步器"""
    
    def __init__(self, config_path: str = "/app/wps-sync/config.json"):
        self.config_path = config_path
        self.config = self._load_config()
        self.sync_dir = Path(self.config.get("sync_dir", "/vol1/1000/wps-sync"))
        self.state_file = Path(self.config.get("state_file", "/app/wps-sync/sync_state.json"))
        self.cookies_file = Path(self.config.get("cookies_file", "/app/wps-sync/cookies.json"))
        
        # 确保目录存在
        self.sync_dir.mkdir(parents=True, exist_ok=True)
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        
        # 加载状态
        self.state = self._load_state()
        
    def _load_config(self) -> dict:
        """加载配置文件"""
        default_config = {
            "sync_dir": "/vol1/1000/wps-sync",
            "state_file": "/app/wps-sync/sync_state.json",
            "cookies_file": "/app/wps-sync/cookies.json",
            "wps_drive_url": "https://drive.wps.cn/",
            "sync_interval_minutes": 60,
            "headless": True,
            "download_timeout": 300
        }
        
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    default_config.update(config)
                    logger.info(f"已加载配置文件")
            except Exception as e:
                logger.error(f"加载配置文件失败: {e}")
        else:
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(default_config, f, indent=2, ensure_ascii=False)
            logger.info(f"已创建默认配置文件")
        
        return default_config
    
    def _load_state(self) -> dict:
        """加载同步状态"""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"加载状态文件失败: {e}")
        return {"last_sync": None, "files": {}}
    
    def _save_state(self):
        """保存同步状态"""
        try:
            with open(self.state_file, 'w', encoding='utf-8') as f:
                json.dump(self.state, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"保存状态文件失败: {e}")
    
    def sync(self) -> bool:
        """执行同步操作"""
        logger.info("=" * 50)
        logger.info("开始 WPS 云盘同步")
        logger.info(f"同步目录: {self.sync_dir}")
        
        try:
            from playwright.sync_api import sync_playwright
            
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=self.config.get("headless", True),
                    args=['--no-sandbox', '--disable-setuid-sandbox']
                )
                
                context = browser.new_context(
                    viewport={'width': 1920, 'height': 1080}
                )
                
                # 加载 cookies
                if self.cookies_file.exists():
                    cookies = json.loads(self.cookies_file.read_text())
                    context.add_cookies(cookies)
                    logger.info(f"已加载 cookies")
                
                page = context.new_page()
                
                try:
                    # 访问 WPS 云盘
                    logger.info("正在连接 WPS 云盘...")
                    page.goto(self.config["wps_drive_url"], wait_until="networkidle", timeout=60000)
                    
                    # 检查是否需要登录
                    if self._need_login(page):
                        if self.config["headless"]:
                            raise RuntimeError("需要登录，请先运行交互模式: python wps_cloud_sync.py --interactive")
                        logger.warning("需要登录 WPS 账号")
                        self._handle_login(page)
                    
                    # 保存 cookies
                    self.cookies_file.write_text(json.dumps(context.cookies()))
                    os.chmod(self.cookies_file, 0o600)
                    
                    # 获取云盘文件列表
                    logger.info("正在获取云盘文件列表...")
                    cloud_files = self._get_cloud_files(page)
                    logger.info(f"发现 {len(cloud_files)} 个云端文件")
                    
                    # 执行同步
                    synced_count = 0
                    for file_info in cloud_files:
                        if not file_info["is_folder"]:
                            if self._download_file(page, file_info):
                                synced_count += 1
                                self.state["files"][file_info["name"]] = {
                                    "size": file_info["size"],
                                    "synced_at": datetime.now().isoformat()
                                }
                    
                    self.state["last_sync"] = datetime.now().isoformat()
                    self._save_state()
                    
                    logger.info(f"同步完成: 成功 {synced_count} 个文件")
                    
                finally:
                    browser.close()
            
            return True
            
        except ImportError:
            logger.error("未安装 playwright，请先运行: pip3 install playwright && playwright install chromium")
            return False
        except Exception as e:
            logger.error(f"同步过程出错: {e}")
            return False
    
    def _need_login(self, page) -> bool:
        """检查是否需要登录"""
        login_indicators = ['login', '扫码登录', '登录']
        for indicator in login_indicators:
            if indicator in page.content().lower():
                return True
        return False
    
    def _handle_login(self, page):
        """处理登录流程"""
        logger.info("等待用户登录...（请在打开的浏览器窗口中扫码登录）")
        max_wait = 300
        start_time = time.time()
        
        while time.time() - start_time < max_wait:
            time.sleep(2)
            if not self._need_login(page):
                logger.info("登录成功！")
                return True
        
        raise TimeoutError("登录超时")
    
    def _get_cloud_files(self, page) -> list:
        """获取云盘文件列表"""
        files = []
        page.wait_for_load_state('networkidle')
        time.sleep(2)
        
        # 简化版本：尝试从页面提取文件信息
        # 注意：实际实现需要根据 WPS 云盘的具体页面结构调整
        try:
            # 等待文件列表容器出现
            page.wait_for_selector('.file-list, .file-item, .drive-file', timeout=10000)
            
            # 提取文件链接
            links = page.locator('a[href*="download"], .file-item').all()
            for link in links:
                try:
                    text = link.inner_text().strip()
                    if text and len(text) > 1:
                        files.append({
                            "name": text,
                            "size": 0,
                            "is_folder": text.endswith('/') or '文件夹' in text
                        })
                except:
                    continue
        except:
            pass
        
        return files
    
    def _download_file(self, page, file_info) -> bool:
        """下载单个文件"""
        try:
            logger.info(f"尝试下载: {file_info['name']}")
            
            # 点击文件并等待下载
            with page.expect_download(timeout=self.config.get("download_timeout", 300) * 1000) as download_info:
                page.locator(f'text={file_info["name"]}').first.click()
            
            download = download_info.value
            save_path = self.sync_dir / file_info["name"]
            download.save_as(str(save_path))
            
            logger.info(f"下载完成: {file_info['name']}")
            return True
        except Exception as e:
            logger.debug(f"下载跳过: {file_info['name']} - {e}")
            return False


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='WPS 云盘同步工具')
    parser.add_argument('--once', action='store_true', help='只运行一次同步')
    parser.add_argument('--interactive', '-i', action='store_true', help='交互模式（用于首次登录）')
    
    args = parser.parse_args()
    
    syncer = WPSCloudSync()
    
    if args.interactive:
        syncer.config["headless"] = False
        syncer.sync()
        return
    
    if args.once:
        success = syncer.sync()
        return 0 if success else 1
    
    # 守护模式
    interval = syncer.config.get("sync_interval_minutes", 60)
    logger.info(f"启动定时同步，间隔: {interval} 分钟")
    
    while True:
        try:
            syncer.sync()
        except Exception as e:
            logger.error(f"同步异常: {e}")
        time.sleep(interval * 60)


if __name__ == "__main__":
    main()
