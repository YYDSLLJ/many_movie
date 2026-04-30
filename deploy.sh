#!/bin/bash
# -*- coding: utf-8 -*-
"""
部署脚本
将项目部署到远程服务器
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
pip install -r requirements.txt

# 创建数据库（如果不存在）
mysql -u root -e "CREATE DATABASE IF NOT EXISTS kui_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

echo "安装完成"
EOF

# 4. 重启服务
echo "[4/4] 重启服务..."
ssh $REMOTE_USER@$REMOTE_HOST << 'EOF'
cd /root/kui_project

# 杀死旧进程
pkill -f "python.*run.py" || true

# 启动新进程
nohup python run.py > /var/log/kui.log 2>&1 &

echo "服务已启动"
EOF

echo "=== 部署完成 ==="
