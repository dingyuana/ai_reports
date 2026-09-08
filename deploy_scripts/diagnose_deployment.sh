#!/bin/bash
# 部署诊断脚本

echo "========================================="
echo "AI报告批阅系统 - 部署诊断"
echo "========================================="

echo "1. 检查Docker是否可用..."
if ! command -v docker &> /dev/null; then
    echo "❌ Docker 未安装或不可用"
    exit 1
else
    echo "✅ Docker 已安装: $(docker --version)"
fi

echo ""
echo "2. 检查Docker权限..."
if docker ps >/dev/null 2>&1; then
    echo "✅ Docker 权限正常"
else
    echo "❌ Docker 权限不足"
    echo "   请运行: sudo usermod -aG docker dy"
    echo "   然后: newgrp docker"
    exit 1
fi

echo ""
echo "3. 检查正在运行的容器..."
RUNNING_CONTAINERS=$(docker ps -q)
if [ -n "$RUNNING_CONTAINERS" ]; then
    echo "✅ 发现正在运行的容器:"
    docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"
else
    echo "⚠️  没有正在运行的容器"
    echo "   需要先启动服务"
fi

echo ""
echo "4. 检查端口监听..."
if command -v netstat &> /dev/null; then
    LISTENING_ON_8000=$(netstat -tlnp 2>/dev/null | grep :8000)
elif command -v ss &> /dev/null; then
    LISTENING_ON_8000=$(ss -tlnp 2>/dev/null | grep :8000)
else
    echo "⚠️  netstat/ss 未安装，跳过端口检查"
    LISTENING_ON_8000=""
fi

if [ -n "$LISTENING_ON_8000" ]; then
    echo "✅ 发现监听在8000端口的服务:"
    echo "$LISTENING_ON_8000"
else
    echo "❌ 未发现监听在8000端口的服务"
fi

echo ""
echo "5. 检查项目中的Docker Compose配置..."
COMPOSE_FILES=("docker-compose.yml" "docker-compose.fast.yml")
for file in "${COMPOSE_FILES[@]}"; do
    if [ -f "$file" ]; then
        echo "✅ 发现 $file"
        APP_PORTS=$(grep -A 5 "ai_report_app:" "$file" | grep -A 10 "ports:" | grep -E "8000:8000" || echo "未找到8000端口映射")
        if [ "$APP_PORTS" != "未找到8000端口映射" ]; then
            echo "   - 8000端口映射已配置"
        else
            echo "   - $APP_PORTS"
        fi
    else
        echo "⚠️  未找到 $file"
    fi
done

echo ""
echo "6. 检查本地IP地址..."
LOCAL_IP=$(hostname -I | awk '{print $1}')
echo "   本机IP地址: $LOCAL_IP"
echo "   127.0.0.1 是本地回环地址，只能在本机访问"
echo "   外部IP ($LOCAL_IP) 需要确保服务绑定到 0.0.0.0"

echo ""
echo "========================================="
echo "诊断建议:"
echo "1. 如果容器未运行，请执行部署脚本:"
echo "   ./final_deployment.sh"
echo ""
echo "2. 如果权限不足，请配置Docker权限:"
echo "   sudo usermod -aG docker dy"
echo "   newgrp docker"
echo ""
echo "3. 访问地址说明:"
echo "   - 本地访问: http://localhost:8000 或 http://127.0.0.1:8000"
echo "   - 外网访问: http://$LOCAL_IP:8000 (如果服务绑定到0.0.0.0)"
echo "   - Docker容器中的应用通常绑定到0.0.0.0:8000"
echo "   - 通过Docker端口映射暴露到主机端口8000"
echo "========================================="