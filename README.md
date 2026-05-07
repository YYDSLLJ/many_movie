# ManyMovie - 多平台视频数据驾驶舱系统

支持 B站、微博、抖音 等多平台的视频数据采集、存储、可视化分析系统。

## 功能特性

- **多平台支持**：B站、微博、抖音视频数据爬取
- **热度分析**：基于互动数据的热度算法
- **情感分析**：评论/弹幕情感倾向分析
- **数据可视化**：ECharts图表 + Vue 3 响应式大屏
- **Cookie池/代理池**：多账号管理

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Flask + SQLAlchemy |
| 数据库 | MySQL |
| 前端 | Vue 3 + ECharts |
| 爬虫 | requests + B站WBI签名 |
| 情感分析 | SnowNLP |
| 定时任务 | APScheduler |

## 项目结构

```
many_movie/
├── run.py                 # 应用入口
├── requirements.txt       # Python依赖
├── config.local.example.py  # 配置示例
├── app/
│   ├── __init__.py       # Flask应用工厂
│   ├── config.py         # 配置类
│   ├── models.py         # 数据模型
│   ├── routes/           # 路由
│   │   ├── api.py        # REST API
│   │   ├── web.py        # 页面路由
│   │   ├── auth.py       # 认证
│   │   └── admin.py      # 管理后台
│   ├── spiders/          # 爬虫
│   │   ├── bilibili.py   # B站爬虫
│   │   └── weibo.py      # 微博爬虫
│   ├── analysis/         # 分析
│   │   ├── heat.py       # 热度算法
│   │   └── sentiment.py  # 情感分析
│   └── visualization/    # 可视化
├── templates/            # HTML模板
└── static/              # 静态资源
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置数据库

```bash
# 创建数据库
mysql -h <host> -u root -p -e "CREATE DATABASE IF NOT EXISTS kui_db CHARACTER SET utf8mb4;"
```

### 3. 配置应用

复制配置示例并编辑：

```bash
cp config.local.example.py config.local.py
# 编辑 config.local.py 填写实际值
```

### 4. 启动服务

```bash
python run.py
```

访问 http://127.0.0.1:8080/

## 配置文档

详细配置说明请参考 [CONFIG.md](CONFIG.md)

## 默认账号

| 用户名 | 密码 |
|--------|------|
| admin | 12345678 |
| lyp | 12345678 |

**注意**：生产环境务必修改密码！

## API接口

| 路由 | 方法 | 说明 |
|------|------|------|
| `/api/videos` | GET | 视频列表 |
| `/api/videos/<id>` | GET | 视频详情 |
| `/api/videos/<id>/refresh` | POST | 刷新数据 |
| `/api/videos/<id>/summary` | GET | 可视化摘要 |
| `/api/videos/<id>/region` | GET | IP省份分布 |
| `/api/videos/<id>/sentiment` | GET | 情感分析 |

## 部署

详细部署指南请参考 [CONFIG.md](CONFIG.md#服务器部署)

### Nginx反向代理

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## License

MIT
