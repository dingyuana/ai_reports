# Docker构建缓存优化策略

## 方案A：配置Docker守护进程（推荐）

通过配置Docker守护进程的默认源加速，可以让所有构建过程受益，而无需修改Dockerfile。

### 配置步骤

创建或编辑 `/etc/docker/daemon.json` 文件：

```json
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
```

然后重启Docker服务：
```bash
sudo systemctl daemon-reload
sudo systemctl restart docker
```

### 效果
- `registry-mirrors` 会影响所有镜像拉取
- `buildkit` 启用现代化构建工具，有更好的缓存机制
- 构建缓存会被更好地管理和复用

## 方案B：使用BuildKit构建（当前已启用）

在当前项目中，我们已经启用BuildKit，可以通过以下命令使用：

```bash
# 构建时启用BuildKit
DOCKER_BUILDKIT=1 docker build -t ai_report_app .

# 或使用docker-compose
DOCKER_BUILDKIT=1 docker-compose build
```

## 方案C：优化Dockerfile层级缓存（已完成）

我们已经优化了Dockerfile，通过以下方式提高缓存利用率：

1. **分组安装依赖**：将相关的包一起安装，减少层级
2. **合理安排COPY指令**：将变化较少的文件先COPY，利用Docker的构建缓存
3. **使用多阶段构建**：分离构建环境和运行环境

## 方案D：利用Docker Build Cache

### 构建时使用缓存
```bash
# 使用已有的构建缓存
docker build --cache-from=ai_report_app:latest -t ai_report_app:new .

# 推送缓存供后续使用
docker push ai_report_app:latest
```

### docker-compose中的缓存使用
```bash
# 构建时使用缓存
docker-compose build --build-arg BUILDKIT_INLINE_CACHE=1

# 启动服务
docker-compose up -d --build
```

## 方案E：最佳实践配置

### 优化后的Dockerfile结构
1. 基础镜像（不变）
2. 系统依赖安装（相对稳定）
3. Python依赖安装（通过requirements.txt控制变化）
4. 应用代码复制（最常变化的部分）

### .dockerignore优化
我们已经配置了.dockerignore文件，避免不必要的文件进入构建上下文：

```
__pycache__/
*.pyc
*.pyo
*.pyd
.Python
.pytest_cache/
.coverage
.git/
.gitignore
README.md
Dockerfile
.dockerignore
*.log
*.sql
.env
.env.local
.env.dev
*.swp
*.swo
*~
node_modules/
npm-debug.log*
.DS_Store
Thumbs.db
.vscode/
.idea/
venv/
env/
.pyenv/
.tox/
dist/
build/
*.egg-info/
```

## 使用建议

1. **对于频繁构建**：使用BuildKit和缓存标记
2. **对于CI/CD环境**：配置全局Docker守护进程设置
3. **对于单个项目**：优化Dockerfile层级顺序

## 验证缓存效果

构建后检查构建时间：
```bash
# 查看构建历史
docker history ai_report_app

# 查看构建期间的时间消耗
DOCKER_BUILDKIT=1 docker build --progress=plain -t ai_report_app .
```

registry-mirrors 只影响镜像拉取，对 apt 无效，但 BuildKit 会缓存外层，减少重复下载，从而整体提升构建效率。