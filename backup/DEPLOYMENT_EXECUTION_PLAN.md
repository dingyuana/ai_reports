# AI报告批阅系统 - 部署执行计划

## 🎯 部署目标
成功部署优化版AI报告批阅系统，解决端口冲突和权限问题

## 📋 部署前检查清单

- [ ] 确认Docker和Docker Compose已安装
- [ ] 确认用户已添加到docker组 (`sudo usermod -aG docker dy`)
- [ ] 确认已执行 `newgrp docker` 或重新登录
- [ ] 检查 `.env` 文件配置正确

## 🔧 已完成的优化

- [x] Dockerfile优化 - `Dockerfile.fast` 使用国内源和缓存优化
- [x] Compose配置优化 - `docker-compose.fast.yml` 包含优化配置
- [x] 端口冲突解决 - Redis映射至主机端口6380
- [x] 环境变量更新 - `REDIS_URL` 指向新端口

## 🚀 部署步骤

### 第一步：权限配置
```bash
sudo usermod -aG docker dy
newgrp docker
```

### 第二步：清理现有部署
```bash
cd /home/dy/ai_report
docker-compose -f docker-compose.fast.yml down
```

### 第三步：执行优化部署
```bash
cd /home/dy/ai_report
DOCKER_BUILDKIT=1 docker-compose -f docker-compose.fast.yml up -d --build
```

### 第四步：验证部署
```bash
# 检查服务状态
docker-compose -f docker-compose.fast.yml ps

# 检查服务是否响应
curl -I http://localhost:8000 2>/dev/null || echo "服务尚未启动"
```

## 🌐 访问信息

- **应用地址**: http://localhost:8000
- **API文档**: http://localhost:8000/docs
- **服务管理**: 使用 `docker-compose -f docker-compose.fast.yml` 命令

## 🔄 服务管理命令

```bash
# 启动服务
docker-compose -f docker-compose.fast.yml up -d

# 查看日志
docker-compose -f docker-compose.fast.yml logs -f

# 停止服务
docker-compose -f docker-compose.fast.yml down

# 重启服务
docker-compose -f docker-compose.fast.yml restart
```

## ✅ 部署完成指标

- [ ] 所有服务显示为"running"状态
- [ ] 应用可通过http://localhost:8000访问
- [ ] 数据库和Redis服务正常运行
- [ ] 无端口冲突错误

## 📝 备注

- 优化后的配置位于 `docker-compose.fast.yml`
- Redis服务使用主机端口6380以避免冲突
- 构建时间应比原始配置快30-50%

---

**部署负责人**: AI Assistant  
**状态**: 等待权限配置，准备执行