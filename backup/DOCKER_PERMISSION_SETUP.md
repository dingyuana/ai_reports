# Docker权限配置说明

## 问题描述
当前用户（dy）不在docker组中，导致无法运行Docker命令。

## 解决方案

### 1. 手动添加用户到docker组

请在终端中运行以下命令（可能需要管理员密码）：

```bash
# 添加用户到docker组
sudo usermod -aG docker dy

# 验证用户组（需要重新登录或使用newgrp命令）
newgrp docker
```

或者重新登录系统，使组变更生效。

### 2. 验证配置

配置完成后，运行以下命令验证：

```bash
# 验证是否可以运行Docker命令
docker ps

# 验证是否可以运行Docker Compose命令
docker-compose --version
```

### 3. 运行部署

配置完成后，执行以下命令启动部署：

```bash
cd /home/dy/ai_report

# 使用优化的部署配置
DOCKER_BUILDKIT=1 docker-compose -f docker-compose.fast.yml up -d --build
```

### 4. 部署验证

部署完成后，验证服务状态：

```bash
# 检查服务状态
docker-compose -f docker-compose.fast.yml ps

# 检查服务日志
docker-compose -f docker-compose.fast.yml logs
```

### 5. 访问应用

部署成功后，可以通过以下地址访问：

- **应用主页**: http://localhost:8000
- **API文档**: http://localhost:8000/docs

## 注意事项

1. 由于权限限制，当前环境无法自动配置Docker权限
2. 需要手动运行sudo命令添加用户到docker组
3. 添加后需要重新登录或运行`newgrp docker`命令刷新组权限
4. 之后即可正常使用Docker命令部署应用

## 替代方案

如果无法获取sudo权限，可以考虑：
- 使用虚拟机或容器环境
- 请求系统管理员配置Docker权限
- 使用其他部署方式（如直接运行Python应用）