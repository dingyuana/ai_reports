# 构建缓存使用指南

## 使用优化的Dockerfile

项目提供了两个Dockerfile：

1. `Dockerfile` - 标准构建文件
2. `Dockerfile.fast` - 优化版本，更适合缓存

## 构建命令

### 使用BuildKit（推荐）
```bash
# 使用BuildKit构建（更高效的缓存机制）
DOCKER_BUILDKIT=1 docker build -f Dockerfile.fast -t ai_report_app:fast .

# 或使用compose
DOCKER_BUILDKIT=1 docker-compose -f docker-compose.fast.yml build
```

### 启用缓存标志
```bash
# 构建时启用内联缓存
docker build --build-arg BUILDKIT_INLINE_CACHE=1 -f Dockerfile.fast -t ai_report_app:fast .

# 使用已存在的镜像作为缓存源
docker build --cache-from=ai_report_app:latest -f Dockerfile.fast -t ai_report_app:fast .
```

## docker-compose使用

### 使用优化配置
```bash
# 使用优化的compose配置
docker-compose -f docker-compose.fast.yml build --build-arg BUILDKIT_INLINE_CACHE=1

# 构建并启动
docker-compose -f docker-compose.fast.yml up --build
```

### 生产环境部署
```bash
# 生产环境部署（使用缓存）
docker-compose -f docker-compose.fast.yml up -d --build --force-recreate=false
```

## 缓存最佳实践

### 1. 依赖安装优化
Dockerfile中已优化依赖安装顺序：
- 系统依赖（变化最少）
- Python包（通过requirements.txt控制变化）
- 应用代码（变化最频繁）

### 2. 多次构建优化
```bash
# 首次构建
DOCKER_BUILDKIT=1 docker build -f Dockerfile.fast -t ai_report_app:latest .

# 后续构建（利用缓存）
DOCKER_BUILDKIT=1 docker build --cache-from=ai_report_app:latest -f Dockerfile.fast -t ai_report_app:new .
```

### 3. CI/CD环境优化
```bash
# 在CI/CD中加载之前的缓存
docker pull ai_report_app:latest || true
docker build --cache-from=ai_report_app:latest -f Dockerfile.fast -t ai_report_app:new .

# 构建后推送新缓存
docker tag ai_report_app:new ai_report_app:latest
docker push ai_report_app:latest
```

## 验证缓存效果

### 检查构建历史
```bash
# 查看构建层使用缓存的情况
docker history ai_report_app:fast

# 查看详细构建过程
DOCKER_BUILDKIT=1 docker build --progress=plain -f Dockerfile.fast -t ai_report_app:fast .
```

### 性能对比
```bash
# 对比标准构建和优化构建的时间
time docker build -f Dockerfile -t ai_report_app:normal .
time docker build -f Dockerfile.fast -t ai_report_app:fast .
```

## 全局优化（系统级别）

如需全局优化，可配置Docker守护进程（需要管理员权限）：

```bash
# 创建配置文件
sudo mkdir -p /etc/docker
sudo tee /etc/docker/daemon.json > /dev/null <<'EOF'
{
  "registry-mirrors": ["https://docker.mirrors.ustc.edu.cn"],
  "builder": {
    "gc": {
      "defaultKeepStorage": "20GB",
      "enabled": true
    }
  },
  "features": {
    "buildkit": true
  }
}
EOF

# 重启Docker服务
sudo systemctl daemon-reload
sudo systemctl restart docker
```

这些优化措施将显著提升Docker构建的缓存利用率，减少重复下载，加快构建速度。