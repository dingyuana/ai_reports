#!/bin/bash
# AI报告批阅系统部署脚本
# 请在配置好Docker权限后运行

echo "==================================="
echo "AI报告批阅系统部署脚本"
echo "==================================="

echo "检查Docker和Docker Compose是否可用..."

# 检查Docker是否可用
if ! command -v docker &> /dev/null; then
    echo "❌ Docker 未安装或不可用"
    echo "请先安装Docker"
    exit 1
fi

# 检查Docker Compose是否可用
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose 未安装或不可用"
    echo "请先安装Docker Compose"
    exit 1
fi

echo "✅ Docker: $(docker --version)"
echo "✅ Docker Compose: $(docker-compose --version)"

# 检查Docker守护进程是否响应
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker守护进程无响应"
    echo "请确保Docker服务正在运行并配置了正确的权限"
    echo "运行: sudo systemctl status docker"
    exit 1
fi

echo "✅ Docker守护进程响应正常"

echo ""
echo "开始部署AI报告批阅系统..."

# 切换到项目目录
cd /home/dy/ai_report

# 检查必要的文件是否存在
if [ ! -f "docker-compose.fast.yml" ]; then
    echo "❌ docker-compose.fast.yml 文件不存在"
    exit 1
fi

if [ ! -f "Dockerfile.fast" ]; then
    echo "❌ Dockerfile.fast 文件不存在"
    exit 1
fi

echo ""
echo "构建并启动服务..."
echo "使用优化的配置文件 (docker-compose.fast.yml)"
echo ""

# 使用优化的配置进行部署
DOCKER_BUILDKIT=1 docker-compose -f docker-compose.fast.yml up -d --build

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ 部署命令已发送"
    echo ""
    echo "等待服务启动..."
    sleep 10
    
    echo ""
    echo "服务状态:"
    docker-compose -f docker-compose.fast.yml ps
    echo ""
    echo "==================================="
    echo "部署完成!"
    echo ""
    echo "应用访问地址: http://localhost:8000"
    echo "API文档: http://localhost:8000/docs"
    echo ""
    echo "查看服务日志: docker-compose -f docker-compose.fast.yml logs -f"
    echo "停止服务: docker-compose -f docker-compose.fast.yml down"
    echo "==================================="
else
    echo "❌ 部署失败"
    echo "请检查错误信息并重试"
    exit 1
fi