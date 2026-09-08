#!/bin/bash
# 修复Docker权限问题脚本

echo "🔧 修复Docker权限问题..."

# 检查当前用户是否在docker组中
if groups $USER | grep -q docker; then
    echo "✅ 用户 $USER 已在docker组中"
else
    echo "⚠️  用户 $USER 不在docker组中，需要添加..."
    echo ""
    echo "请运行以下命令以添加用户到docker组："
    echo "  sudo groupadd docker 2>/dev/null || true  # 如果组不存在则创建"
    echo "  sudo usermod -aG docker $USER"
    echo "  newgrp docker"
    echo ""
    echo "然后重新运行部署命令。"
    exit 1
fi

# 检查Docker服务是否运行
if systemctl is-active --quiet docker; then
    echo "✅ Docker服务正在运行"
else
    echo "⚠️  Docker服务未运行"
    echo "请运行以下命令启动Docker服务："
    echo "  sudo systemctl start docker"
    echo "  sudo systemctl enable docker"
    exit 1
fi

# 检查Docker是否响应
if docker info >/dev/null 2>&1; then
    echo "✅ Docker守护进程响应正常"
else
    echo "❌ Docker守护进程无响应"
    echo "请检查Docker服务状态："
    echo "  sudo systemctl status docker"
    exit 1
fi

echo ""
echo "🎉 Docker权限配置检查完成！"
echo "现在您可以运行部署命令："
echo "  docker-compose up -d --build"
echo "或"
echo "  docker build -t ai_report_app ."