#!/bin/bash
# -*- coding: utf-8 -*-
"""
部署脚本
将项目部署到远程服务器 manymovies.xyz
"""

set -e

# 配置
REMOTE_HOST="120.24.224.245"
REMOTE_USER="root"
REMOTE_DIR="/root/kui_project"
LOCAL_DIR="/mnt/d/python_pachong/kui/many_movie"

echo "=== 开始部署到 $REMOTE_HOST ==="

# 1. 打包项目
echo "[1/4] 打包项目..."
cd "$LOCAL_DIR"
tar --exclude='__pycache__' \
    --exclude='*.pyc' \
    --exclude='.git' \
    --exclude='venv' \
    -czf /tmp/kui_project.tar.gz .

# 2. 上传到服务器
echo "[2/4] 上传到服务器..."
ssh $REMOTE_USER@$REMOTE_HOST "mkdir -p $REMOTE_DIR"
scp /tmp/kui_project.tar.gz $REMOTE_USER@$REMOTE_HOST:/tmp/

# 3. 解压并安装
echo "[3/4] 安装依赖..."
ssh $REMOTE_USER@$REMOTE_HOST << 'EOF'
cd /root/kui_project
tar -xzf /tmp/kui_project.tar.gz

# 安装Python依赖
pip3 install -r requirements.txt

echo "安装完成"
EOF

# 4. 重启服务
echo "[4/4] 重启服务..."
ssh $REMOTE_USER@$REMOTE_HOST << 'EOF'
# 杀死旧进程
pkill -f "python.*run.py" || true

# 启动新进程（后台运行）
cd /root/kui_project
nohup python3 run.py > flask.log 2>&1 &

# 等待启动
sleep 3

# 检查进程
if pgrep -f "python.*run.py" > /dev/null; then
    echo "服务已启动"
else
    echo "启动失败，查看日志："
    cat /root/kui_project/flask.log
fi
EOF

echo "=== 部署完成 ==="
echo ""
echo "服务地址: http://120.24.224.245:8080"
echo "域名: http://manymovies.xyz (需要配置Nginx)"
