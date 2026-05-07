# 配置文档

## 概述

项目配置支持三种方式（按优先级从高到低）：
1. **环境变量** - 适合生产环境和Docker部署
2. **config.local.py** - 适合本地开发，不提交到GitHub
3. **默认值** - 仅供测试，生产环境必须修改

---

## 快速配置

### 方式一：创建 config.local.py（推荐本地开发）

复制示例配置：

```bash
cp config.local.example.py config.local.py
```

编辑 `config.local.py`，填写实际值：

```python
SECRET_KEY = 'your-secret-key-change-me-in-production'
MYSQL_HOST = '120.24.224.245'
MYSQL_PORT = 3306
MYSQL_USER = 'user_test1'
MYSQL_PASSWORD = '12345678'
MYSQL_DATABASE = 'kui_db'
BILIBILI_COOKIE = 'your-bilibili-cookie-here'
```

### 方式二：环境变量（推荐生产部署）

```bash
export MYSQL_HOST=120.24.224.245
export MYSQL_USER=user_test1
export MYSQL_PASSWORD=12345678
export MYSQL_DATABASE=kui_db
export SECRET_KEY=your-secret-key-change-me
export BILIBILI_COOKIE='your-bilibili-cookie'
```

---

## 配置项详解

### 数据库配置

| 配置项 | 环境变量 | 默认值 | 说明 |
|--------|----------|--------|------|
| `MYSQL_HOST` | `MYSQL_HOST` | `127.0.0.1` | MySQL服务器地址 |
| `MYSQL_PORT` | `MYSQL_PORT` | `3306` | MySQL端口 |
| `MYSQL_USER` | `MYSQL_USER` | `root` | 数据库用户名 |
| `MYSQL_PASSWORD` | `MYSQL_PASSWORD` | `123456` | 数据库密码 |
| `MYSQL_DATABASE` | `MYSQL_DATABASE` | `kui_db` | 数据库名 |

### Redis配置（预留）

| 配置项 | 环境变量 | 默认值 | 说明 |
|--------|----------|--------|------|
| `REDIS_HOST` | `REDIS_HOST` | `127.0.0.1` | Redis服务器地址 |
| `REDIS_PORT` | `REDIS_PORT` | `6379` | Redis端口 |
| `REDIS_DB` | `REDIS_DB` | `0` | Redis数据库编号 |

### 爬虫配置

| 配置项 | 环境变量 | 默认值 | 说明 |
|--------|----------|--------|------|
| `BILIBILI_COOKIE` | `BILIBILI_COOKIE` | 空 | B站Cookie，用于获取评论等数据 |
| `WEIBO_COOKIE` | `WEIBO_COOKIE` | 空 | 微博Cookie |
| `USER_AGENT` | `USER_AGENT` | Chrome UA | HTTP User-Agent |

### 其他配置

| 配置项 | 环境变量 | 默认值 | 说明 |
|--------|----------|--------|------|
| `SECRET_KEY` | `SECRET_KEY` | `dev-secret-key...` | Flask密钥，生产环境必须修改 |
| `FONT_PATH` | `FONT_PATH` | `/usr/share/...` | 中文分词/情感分析字体路径 |

---

## 获取B站Cookie

1. 打开B站并登录 https://www.bilibili.com
2. 按 F12 打开开发者工具
3. 切换到 Network 标签
4. 刷新页面，任意选择一个请求
5. 在请求头中找到 `Cookie` 字段
6. 复制完整Cookie值到配置中

---

## 启动命令

### 本地开发（需先配置数据库）

```bash
cd /path/to/many_movie
python3 run.py
```

### 使用环境变量

```bash
MYSQL_HOST=120.24.224.245 \
MYSQL_USER=user_test1 \
MYSQL_PASSWORD=12345678 \
MYSQL_DATABASE=kui_db \
python3 run.py
```

### 使用 config.local.py

```bash
# 确保 config.local.py 已配置
python3 run.py
```

### 生产环境（使用gunicorn）

```bash
gunicorn -c gunicorn_config.py run:app
```

---

## 服务器部署

### 1. 创建数据库

```sql
CREATE DATABASE IF NOT EXISTS kui_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'user_test1'@'%' IDENTIFIED BY '12345678';
GRANT ALL PRIVILEGES ON *.* TO 'user_test1'@'%' WITH GRANT OPTION;
FLUSH PRIVILEGES;
```

### 2. 安装依赖

```bash
pip3 install -r requirements.txt
```

### 3. 配置并启动

```bash
# 方式一：环境变量
MYSQL_HOST=120.24.224.245 \
MYSQL_USER=user_test1 \
MYSQL_PASSWORD=12345678 \
nohup python3 run.py > flask.log 2>&1 &

# 方式二：创建 config.local.py 后启动
nohup python3 run.py > flask.log 2>&1 &
```

### 4. 验证

```bash
curl http://127.0.0.1:8080/
```

---

## 配置检查清单

- [ ] 修改 `SECRET_KEY` 为随机字符串
- [ ] 配置正确的 MySQL 连接信息
- [ ] 配置 B站 Cookie（如需爬取评论）
- [ ] 确保服务器防火墙开放 8080 端口
