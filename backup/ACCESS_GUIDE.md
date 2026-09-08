# AI报告批阅系统 - 访问指南

## 当前状态
- **Docker权限**: 未配置
- **服务运行**: 未启动
- **访问状态**: 无法访问

## 问题根本原因
无法访问 `http://192.168.61.125:8000` 的根本原因是Docker权限未配置，导致服务未启动。

## 解决方案

### 1. 配置Docker权限（必须）
```bash
sudo usermod -aG docker dy
newgrp docker
```

### 2. 启动服务
```bash
cd /home/dy/ai_report
./final_deployment.sh
```

### 3. 验证服务
```bash
docker-compose -f docker-compose.fast.yml ps
```

## 访问地址

### 成功部署后
- **本地访问**: http://localhost:8000
- **外部访问**: http://192.168.61.125:8000

## 状态检查

### 检查Docker权限
```bash
docker ps
```

### 检查服务状态
```bash
docker-compose -f docker-compose.fast.yml ps
```

### 检查端口监听
```bash
netstat -tlnp | grep :8000
```

## 重要提醒

1. **必须先配置权限** - 否则无法启动任何服务
2. **服务启动需要时间** - 容器启动可能需要几分钟
3. **端口冲突已解决** - 使用了备用端口（数据库5433，Redis 6380）

完成权限配置和部署后，您将能够访问AI报告批阅系统。