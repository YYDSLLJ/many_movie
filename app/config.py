# -*- coding: utf-8 -*-
import os
import importlib.util


class Config:
    """应用配置类

    配置加载顺序（按优先级从高到低）：
    1. 环境变量
    2. config.local.py（本地配置，不提交到GitHub）
    3. 默认值
    """

    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')

    # MySQL
    MYSQL_HOST = os.getenv('MYSQL_HOST', '127.0.0.1')
    MYSQL_PORT = int(os.getenv('MYSQL_PORT', 3306))
    MYSQL_USER = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '123456')
    MYSQL_DATABASE = os.getenv('MYSQL_DATABASE', 'kui_db')

    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}"
        "?charset=utf8mb4"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_POOL_RECYCLE = 3600
    SQLALCHEMY_POOL_PRE_PING = True

    # Redis（预留）
    REDIS_HOST = os.getenv('REDIS_HOST', '127.0.0.1')
    REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))
    REDIS_DB = int(os.getenv('REDIS_DB', 0))

    # 爬虫配置
    # B站Cookie：从浏览器开发者工具获取，建议通过环境变量设置
    BILIBILI_COOKIE = os.getenv('BILIBILI_COOKIE', '')
    WEIBO_COOKIE = os.getenv('WEIBO_COOKIE', '')
    USER_AGENT = os.getenv('USER_AGENT', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')

    # 情感分析字体
    FONT_PATH = os.getenv('FONT_PATH', '/usr/share/fonts/truetype/simhei.ttf')

    # 调度器
    SCHEDULER_API_ENABLED = True

    def __init__(self):
        """尝试加载本地配置"""
        self._load_local_config()

    def _load_local_config(self):
        """从 config.local.py 加载本地配置（如果存在）"""
        local_config_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'config.local.py'
        )
        if os.path.exists(local_config_path):
            spec = importlib.util.spec_from_file_location("config.local", local_config_path)
            local_module = importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(local_module)
                # 应用本地配置
                for attr in dir(local_module):
                    if not attr.startswith('_') and attr.isupper():
                        setattr(self, attr, getattr(local_module, attr))
                # 更新数据库URI
                self.SQLALCHEMY_DATABASE_URI = (
                    f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
                    "?charset=utf8mb4"
                )
            except Exception as e:
                print(f"Warning: Failed to load config.local.py: {e}")
