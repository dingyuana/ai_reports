# AI报告批阅系统 - 更新的部署说明

## 部署状态
- 当前部署遇到多个端口冲突问题：
  1. Redis端口6379已被占用 → 已更新为映射到主机端口6380
  2. PostgreSQL端口5432已被占用 → 已更新为映射到主机端口5433
- 已更新配置文件以解决端口冲突
- 需要解决Docker权限问题以完成部署

## 解决步骤

### 1. 解决Docker权限问题
首先需要将当前用户添加到docker组：

```bash
# 将用户添加到docker组（需要管理员权限）
sudo usermod -aG docker dy

# 刷新组权限（或重新登录）
newgrp docker
```

### 2. 停止当前冲突的服务
在解决权限问题后，停止当前可能导致端口冲突的服务：

```bash
# 停止任何可能正在运行的旧服务
cd /home/dy/ai_report
docker-compose -f docker-compose.fast.yml down
```

### 3. 启动优化部署
```bash
# 使用优化配置启动服务
cd /home/dy/ai_report
DOCKER_BUILDKIT=1 docker-compose -f docker-compose.fast.yml up -d --build
```

## 重要变更

### 端口映射变更
- PostgreSQL服务：主机端口5433 → 容器端口5432
- Redis服务：主机端口6380 → 容器端口6379
- 应用服务：主机端口8000 → 容器端口8000

### 配置文件更新
- docker-compose.fast.yml: 已更新端口映射和环境变量

## 验证部署

部署完成后，验证服务状态：

```bash
# 检查服务状态
docker-compose -f docker-compose.fast.yml ps

# 检查服务日志
docker-compose -f docker-compose.fast.yml logs

# 检查特定服务日志
docker-compose -f docker-compose.fast.yml logs app
docker-compose -f docker-compose.fast.yml logs redis
docker-compose -f docker-compose.fast.yml logs db
```

## 访问应用

- **主应用**: http://localhost:8000
- **API文档**: http://localhost:8000/docs

## 故障排除

### 端口仍然被占用
如果5433或6380端口也被占用，可以修改docker-compose.fast.yml中的端口映射：

```yaml
  db:
    # ... 其他配置
    ports:
      - "5434:5432"  # 使用不同的主机端口

  redis:
    # ... 其他配置
    ports:
      - "6381:6379"  # 使用不同的主机端口
```

### 权限问题持续存在
如果Docker权限问题持续存在：

1. 检查用户是否已正确添加到docker组：
   ```bash
   groups dy
   ```

2. 确保Docker服务正在运行：
   ```bash
   sudo systemctl status docker
   ```

### 构建失败
如果构建失败，尝试清理Docker构建缓存：
```bash
docker builder prune -a
```

## 管理命令

```bash
# 启动服务
docker-compose -f docker-compose.fast.yml up -d

# 停止服务
docker-compose -f docker-compose.fast.yml down

# 重启服务
docker-compose -f docker-compose.fast.yml restart

# 查看日志
docker-compose -f docker-compose.fast.yml logs -f

# 重新构建并启动
docker-compose -f docker-compose.fast.yml up -d --build
```

## 完成确认

部署成功后，您将拥有一个完全功能的AI报告批阅系统，具备以下特性：

- 优化的Docker构建配置
- 国内镜像源加速
- 数据库和缓存服务
- 高效的构建缓存利用
- 正确的端口映射（解决冲突问题）

请按顺序执行上述步骤以完成部署。