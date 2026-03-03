# WPS 云盘同步工具 for fnOS

自动将 WPS 个人版云盘内容同步到 fnOS 本地目录。

## 功能特点

- ✅ 单向同步：WPS 云盘 → fnOS
- ✅ 定时自动同步（默认每小时）
- ✅ 支持 Playwright 浏览器自动化
- ✅ Cookies 持久化，无需重复登录
- ✅ 增量同步（判断文件变更）
- ✅ 详细的日志记录

## 环境要求

- fnOS 1.1.23 (x86)
- Python 3.8+
- Playwright

## 安装步骤

### 1. 安装依赖

```bash
# 更新系统
sudo apt update

# 安装 Python 依赖
pip3 install playwright
playwright install chromium
```

### 2. 部署脚本

```bash
# 创建目录
sudo mkdir -p /app/wps-sync
sudo mkdir -p /vol1/1000/wps-sync

# 复制脚本
sudo cp wps_cloud_sync.py /app/wps-sync/
sudo chmod +x /app/wps-sync/wps_cloud_sync.py

# 创建日志目录
sudo mkdir -p /var/log
sudo touch /var/log/wps-sync.log
sudo chmod 666 /var/log/wps-sync.log
```

### 3. 首次使用 - 登录 WPS

```bash
# 交互式登录（打开可见浏览器）
cd /app/wps-sync
python3 wps_cloud_sync.py --interactive
```

在打开的浏览器中扫码或输入账号密码登录 WPS 云盘。
登录完成后，脚本会自动保存 cookies。

### 4. 测试同步

```bash
# 运行单次同步
cd /app/wps-sync
python3 wps_cloud_sync.py --once
```

### 5. 设置定时任务

```bash
# 编辑 crontab
crontab -e

# 添加定时任务（每小时运行一次）
0 * * * * cd /app/wps-sync && python3 wps_cloud_sync.py --once >> /var/log/wps-sync.log 2>&1
```

## 配置文件

配置文件位置：`/app/wps-sync/config.json`

```json
{
  "sync_dir": "/vol1/1000/wps-sync",
  "state_file": "/app/wps-sync/sync_state.json",
  "cookies_file": "/app/wps-sync/cookies.json",
  "wps_drive_url": "https://drive.wps.cn/",
  "sync_interval_minutes": 60,
  "headless": true,
  "download_timeout": 300
}
```

## 使用方法

### 命令行选项

```bash
# 交互模式（首次登录）
python3 wps_cloud_sync.py --interactive

# 单次同步
python3 wps_cloud_sync.py --once

# 守护模式（持续定时同步）
python3 wps_cloud_sync.py
```

### 快速部署脚本

```bash
#!/bin/bash
# install.sh

set -e

echo "正在安装 WPS 云盘同步工具..."

# 安装依赖
pip3 install playwright
playwright install chromium

# 创建目录
sudo mkdir -p /app/wps-sync
sudo mkdir -p /vol1/1000/wps-sync
sudo mkdir -p /var/log

# 复制文件
sudo cp wps_cloud_sync.py /app/wps-sync/
sudo cp config.json /app/wps-sync/ 2>/dev/null || true

# 设置权限
sudo chmod +x /app/wps-sync/wps_cloud_sync.py

echo "安装完成！"
echo ""
echo "下一步："
echo "1. 运行交互模式登录："
echo "   cd /app/wps-sync && python3 wps_cloud_sync.py --interactive"
echo ""
echo "2. 设置定时任务（可选）："
echo "   crontab -e"
echo "   添加：0 * * * * cd /app/wps-sync && python3 wps_cloud_sync.py --once"
```

## 常见问题

### Q: 登录后还是提示需要登录？
A: 删除 cookies 文件重新登录：
```bash
rm /app/wps-sync/cookies.json
python3 wps_cloud_sync.py --interactive
```

### Q: 找不到文件？
A: WPS 云盘页面结构可能变化，需要更新选择器。查看 `wps_cloud_sync.py` 中的 `_get_cloud_files` 方法。

### Q: 定时任务没有执行？
A: 检查 cron 日志：
```bash
# 查看定时任务日志
tail -f /var/log/wps-sync.log

# 检查 cron 进程
ps aux | grep cron
```

## 日志

日志位置：`/var/log/wps-sync.log`

查看实时日志：
```bash
tail -f /var/log/wps-sync.log
```

## 文件结构

```
/app/wps-sync/
├── wps_cloud_sync.py      # 主程序
├── config.json             # 配置文件
├── cookies.json            # 登录凭证
├── sync_state.json         # 同步状态
└── README.md               # 说明文档

/vol1/1000/wps-sync/
├── 同步的文件1.docx
├── 同步的文件2.xlsx
└── ...

/var/log/
└── wps-sync.log            # 日志文件
```

## 注意事项

1. ⚠️ WPS 个人版没有官方 API，本工具使用浏览器自动化方式实现
2. ⚠️ 页面结构变化可能导致工具失效，需要定期维护
3. ⚠️ 请遵守 WPS 的使用条款
4. ⚠️ 大量文件同步时请注意带宽和存储空间
5. ⚠️ 建议在非高峰时段执行同步任务

## 技术支持

如遇问题，请检查：
1. Python 和 Playwright 是否正确安装
2. WPS 账号是否能正常登录
3. 同步目录是否有写权限
4. 系统日志中的错误信息
