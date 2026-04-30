# 服务启动与关闭

## 启动命令

```bash
cd /mnt/d/python_pachong/kui/many_movie
MYSQL_HOST=120.24.224.245 MYSQL_USER=user_test1 MYSQL_PASSWORD=12345678 python3 run.py
```

服务地址：`http://127.0.0.1:8080`

## 关闭服务

```bash
pkill -f "python3 run.py"
```

或通过 PID 关闭：

```bash
# 查找进程
ps aux | grep "python3 run.py"

# 关闭对应 PID（假设 1516）
kill 1516
```

## 数据库信息

- MySQL 地址：120.24.224.245
- 用户：user_test1
- 密码：12345678
