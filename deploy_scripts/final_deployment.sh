#!/bin/bash
# 最终部署脚本 - 在获得Docker权限后运行

echo "========================================="
echo "AI报告批阅系统 - 最终部署脚本"
echo "========================================="

echo "检查Docker权限..."

# 检查是否可以运行Docker命令
if ! docker ps >/dev/null 2>&1; then
    echo "❌ 无法运行Docker命令，请确保："
    echo "   1. 已将用户添加到docker组: sudo usermod -aG docker dy"
    echo "   2. 已刷新组权限: newgrp docker"
    echo "   3. Docker服务正在运行"
    exit 1
fi

echo "✅ Docker权限正常"

# 切换到项目目录
cd /home/dy/ai_report

echo ""
echo "停止任何正在运行的服务..."
docker-compose -f docker-compose.fast.yml down

echo ""
echo "使用更新的配置启动服务..."
echo "端口映射变更："
echo "  - PostgreSQL: 主机5433 → 容器5432"
echo "  - Redis: 主机6380 → 容器6379"
echo "  - 应用: 主机8000 → 容器8000"

echo ""
echo "开始构建并启动服务..."
DOCKER_BUILDKIT=1 docker-compose -f docker-compose.fast.yml up -d --build

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ 部署命令已发送"
    echo ""
    echo "等待服务启动..."
    sleep 15
    
    echo ""
    echo "服务状态:"
    docker-compose -f docker-compose.fast.yml ps
    echo ""
    echo "========================================="
    echo "部署完成!"
    echo ""
    echo "应用访问地址: http://localhost:8000"
    echo "API文档: http://localhost:8000/docs"
    echo ""
    echo "注意：数据库现在映射到主机端口5433"
    echo "      Redis现在映射到主机端口6380"
    echo ""
    echo "查看服务日志: docker-compose -f docker-compose.fast.yml logs -f"
    echo "停止服务: docker-compose -f docker-compose.fast.yml down"
    echo "========================================="
else
    echo "❌ 部署失败"
    echo "请检查错误信息并重试"
    exit 1
fi