#!/bin/bash
# WPS 云盘同步工具测试脚本

set -e

echo "==================================="
echo "WPS 云盘同步工具 - 环境检查"
echo "==================================="
echo ""

# 检查 Python
echo "1. 检查 Python..."
python3 --version

# 检查 Playwright
echo ""
echo "2. 检查 Playwright..."
python3 -c "import playwright; print(f'Playwright: {playwright.__version__}')" || echo "❌ Playwright 未安装"

# 检查脚本语法
echo ""
echo "3. 检查脚本语法..."
python3 -m py_compile wps_cloud_sync.py && echo "✅ 脚本语法正确"

# 测试导入
echo ""
echo "4. 测试模块导入..."
python3 -c "from wps_cloud_sync import WPSCloudSync; print('✅ 模块导入成功')"

# 测试配置加载
echo ""
echo "5. 测试配置加载..."
python3 -c "
from wps_cloud_sync import WPSCloudSync
s = WPSCloudSync()
print(f'✅ 同步目录: {s.sync_dir}')
print(f'✅ 状态文件: {s.state_file}')
"

# 检查目录权限
echo ""
echo "6. 检查目录..."
mkdir -p /tmp/wps-sync-test
echo "✅ 测试目录创建成功"

# 显示帮助
echo ""
echo "7. 显示命令行帮助..."
python3 wps_cloud_sync.py --help

echo ""
echo "==================================="
echo "✅ 环境检查完成！"
echo "==================================="
echo ""
echo "下一步："
echo ""
echo "1. 交互式登录（首次使用）："
echo "   python3 wps_cloud_sync.py --interactive"
echo ""
echo "2. 单次同步测试："
echo "   python3 wps_cloud_sync.py --once"
echo ""
echo "3. 启动定时守护进程："
echo "   python3 wps_cloud_sync.py"
