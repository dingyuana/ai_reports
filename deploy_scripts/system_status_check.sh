#!/bin/bash
# 系统状态检查脚本

echo "========================================="
echo "AI报告批阅系统 - 系统状态检查"
echo "========================================="

echo "1. 检查sudo权限问题..."
if sudo -n true 2>/dev/null; then
    echo "✅ sudo 权限正常"
    SUDO_AVAILABLE=true
else
    echo "❌ sudo 权限异常: $(sudo -n true 2>&1 | head -1)"
    SUDO_AVAILABLE=false
fi

echo ""
echo "2. 检查Docker服务状态..."
if [ "$SUDO_AVAILABLE" = true ]; then
    if sudo systemctl is-active --quiet docker; then
        echo "✅ Docker 服务正在运行"
        DOCKER_SERVICE_RUNNING=true
    else
        echo "❌ Docker 服务未运行"
        DOCKER_SERVICE_RUNNING=false
    fi
else
    echo "⚠️  无法检查 Docker 服务状态 (需要sudo权限)"
    DOCKER_SERVICE_RUNNING=unknown
fi

echo ""
echo "3. 检查用户组..."
GROUPS=$(groups)
echo "当前用户组: $GROUPS"
if echo "$GROUPS" | grep -q "docker"; then
    echo "✅ 用户在 docker 组中"
    DOCKER_GROUP=true
else
    echo "❌ 用户不在 docker 组中"
    DOCKER_GROUP=false
fi

echo ""
echo "4. 检查Docker是否可执行..."
if command -v docker &> /dev/null; then
    echo "✅ Docker 命令可用: $(docker --version)"
    DOCKER_COMMAND=true
else
    echo "❌ Docker 命令不可用"
    DOCKER_COMMAND=false
fi

echo ""
echo "5. 检查Docker权限..."
if [ "$DOCKER_COMMAND" = true ]; then
    if docker ps >/dev/null 2>&1; then
        echo "✅ Docker 权限正常"
        DOCKER_PERMISSION=true
    else
        echo "❌ Docker 权限不足"
        DOCKER_PERMISSION=false
    fi
else
    echo "⚠️  无法检查 Docker 权限 (命令不可用)"
    DOCKER_PERMISSION=unknown
fi

echo ""
echo "6. 检查端口监听情况..."
if command -v netstat &> /dev/null; then
    PORT_8000_LISTENING=$(netstat -tlnp 2>/dev/null | grep :8000 | grep LISTEN)
elif command -v ss &> /dev/null; then
    PORT_8000_LISTENING=$(ss -tlnp 2>/dev/null | grep :8000 | grep LISTEN)
else
    PORT_8000_LISTENING=""
    echo "⚠️  netstat/ss 未安装"
fi

if [ -n "$PORT_8000_LISTENING" ]; then
    echo "✅ 8000端口正在监听:"
    echo "   $PORT_8000_LISTENING"
    PORT_8000_ACTIVE=true
else
    echo "❌ 8000端口未在监听"
    PORT_8000_ACTIVE=false
fi

echo ""
echo "7. 检查Docker容器状态..."
if [ "$DOCKER_PERMISSION" = true ]; then
    RUNNING_CONTAINERS=$(docker ps -q)
    if [ -n "$RUNNING_CONTAINERS" ]; then
        echo "✅ 发现运行中的容器:"
        docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"
    else
        echo "❌ 没有运行中的容器"
    fi
elif [ "$SUDO_AVAILABLE" = true ]; then
    RUNNING_CONTAINERS=$(sudo docker ps -q 2>/dev/null)
    if [ -n "$RUNNING_CONTAINERS" ]; then
        echo "✅ 发现运行中的容器 (使用sudo):"
        sudo docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}" 2>/dev/null
    else
        echo "❌ 没有运行中的容器"
    fi
else
    echo "⚠️  无法检查容器状态 (Docker权限不足)"
fi

echo ""
echo "========================================="
echo "状态总结:"
echo "========================================="

echo "Sudo权限: $([ "$SUDO_AVAILABLE" = true ] && echo "✅" || echo "❌")"
echo "Docker服务: $([ "$DOCKER_SERVICE_RUNNING" = true ] && echo "✅" || ([ "$DOCKER_SERVICE_RUNNING" = false ] && echo "❌" || echo "?"))"
echo "Docker组: $([ "$DOCKER_GROUP" = true ] && echo "✅" || echo "❌")"
echo "Docker命令: $([ "$DOCKER_COMMAND" = true ] && echo "✅" || echo "❌")"
echo "Docker权限: $([ "$DOCKER_PERMISSION" = true ] && echo "✅" || ([ "$DOCKER_PERMISSION" = false ] && echo "❌" || echo "?"))"
echo "端口8000: $([ "$PORT_8000_ACTIVE" = true ] && echo "✅" || echo "❌")"

echo ""
echo "========================================="
if [ "$SUDO_AVAILABLE" = false ]; then
    echo "🚨 首要问题: Sudo权限异常"
    echo "   需要管理员修复: sudo chmod u+s /usr/bin/sudo"
    echo "   然后将用户添加到docker组: sudo usermod -aG docker dy"
elif [ "$DOCKER_GROUP" = false ]; then
    echo "🚨 主要问题: 用户不在docker组中"
    echo "   需要: sudo usermod -aG docker dy"
    echo "   然后: newgrp docker"
elif [ "$DOCKER_PERMISSION" = false ]; then
    echo "🚨 主要问题: Docker权限不足"
    echo "   可能需要: newgrp docker"
    echo "   或重新登录以刷新组权限"
elif [ "$PORT_8000_ACTIVE" = false ]; then
    echo "🚨 主要问题: 8000端口未监听"
    echo "   服务可能未启动或启动失败"
    echo "   需要检查服务状态并启动"
else
    echo "✅ 系统状态正常"
    echo "   如果仍然无法访问，请检查网络配置"
fi
echo "========================================="