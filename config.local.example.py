# -*- coding: utf-8 -*-
"""
本地配置示例文件

复制此文件为 config.local.py 并填写实际值
config.local.py 不会提交到 GitHub
"""

SECRET_KEY = 'your-secret-key-change-me-in-production'

# MySQL 数据库配置
MYSQL_HOST = '120.24.224.245'
MYSQL_PORT = 3306
MYSQL_USER = 'user_test1'
MYSQL_PASSWORD = '12345678'
MYSQL_DATABASE = 'kui_db'

# Redis 配置（预留）
REDIS_HOST = '127.0.0.1'
REDIS_PORT = 6379
REDIS_DB = 0

# B站 Cookie（从浏览器开发者工具获取）
BILIBILI_COOKIE = 'your-bilibili-cookie-here'

# 微博 Cookie（如需爬取微博）
WEIBO_COOKIE = ''

# 中文字体路径（Linux服务器）
FONT_PATH = '/usr/share/fonts/truetype/simhei.ttf'
