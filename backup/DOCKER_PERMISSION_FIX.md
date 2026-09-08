# Docker权限配置指南

## 问题描述
当前用户（dy）没有运行Docker命令的权限，出现以下错误：
```
permission denied while trying to connect to the Docker daemon socket
```

## 解决方案

### 1. 将用户添加到docker组
需要使用管理员权限将当前用户添加到docker组：

```bash
# 使用管理员权限将用户添加到docker组
sudo usermod -aG docker dy
```

### 2. 刷新组权限
添加用户到组后，需要刷新权限：

```bash
# 方法1：使用newgrp命令（推荐）
newgrp docker

# 方法2：或者直接重新登录系统
```

### 3. 验证权限配置
权限配置完成后，验证是否可以运行Docker命令：

```bash
# 验证Docker是否可用
docker ps

# 验证Docker Compose是否可用
docker-compose --version
```

## 重要提醒

如果系统提示`sudo: /usr/bin/sudo must be owned by uid 0 and have the setuid bit set`错误：

1. **不要继续使用sudo** - 这意味着sudo权限已损坏
2. 联系系统管理员修复sudo权限
3. 或者使用其他方式获取管理员权限

## 完成权限配置后

完成权限配置后，您可以：

1. 运行部署脚本：
   ```bash
   cd /home/dy/ai_report
   ./final_deployment.sh
   ```

2. 或直接使用Docker命令：
   ```bash
   cd /home/dy/ai_report
   DOCKER_BUILDKIT=1 docker-compose -f docker-compose.fast.yml up -d --build
   ```

## 端口映射说明

请注意，我们已经更新了端口配置以解决冲突：
- PostgreSQL: 主机端口5433 → 容器端口5432
- Redis: 主机端口6380 → 容器端口6379
- 应用: 主机端口8000 → 容器端口8000

这些配置已更新到`docker-compose.fast.yml`文件中。

## 故障排除

如果权限配置后仍然无法运行Docker命令：

1. 检查用户是否已正确添加到docker组：
   ```bash
   groups dy
   ```

2. 确认Docker服务正在运行：
   ```bash
   sudo systemctl status docker
   ```

3. 如果仍然有问题，请联系系统管理员。