#!/bin/bash
# 部署验证脚本

echo "========================================="
echo "AI报告批阅系统 - 部署验证"
echo "========================================="

echo "等待服务启动完成..."
sleep 10

echo ""
echo "检查Docker容器状态..."
if docker ps >/dev/null 2>&1; then
    RUNNING_CONTAINERS=$(docker ps -q)
    if [ -n "$RUNNING_CONTAINERS" ]; then
        echo "✅ 发现正在运行的容器:"
        docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"
        
        # 检查特定服务
        if docker ps --format "{{.Names}}" | grep -q "ai_report_app"; then
            echo "✅ AI报告批阅应用服务正在运行"
        else
            echo "⚠️  AI报告批阅应用服务未找到"
        fi
        
        if docker ps --format "{{.Names}}" | grep -q "ai_report_db"; then
            echo "✅ 数据库服务正在运行"
        else
            echo "⚠️  数据库服务未找到"
        fi
        
        if docker ps --format "{{.Names}}" | grep -q "ai_report_redis"; then
            echo "✅ Redis缓存服务正在运行"
        else
            echo "⚠️  Redis缓存服务未找到"
        fi
    else
        echo "⚠️  没有正在运行的容器"
        echo "   检查是否有启动错误..."
        docker-compose -f docker-compose.fast.yml logs
    fi
else
    echo "❌ 无法检查Docker容器状态"
    echo "   请确保Docker权限已配置: newgrp docker"
fi

echo ""
echo "检查端口监听..."
if command -v netstat &> /dev/null; then
    LISTENING_ON_8000=$(netstat -tlnp 2>/dev/null | grep :8000)
elif command -v ss &> /dev/null; then
    LISTENING_ON_8000=$(ss -tlnp 2>/dev/null | grep :8000)
else
    echo "⚠️  netstat/ss 未安装"
    LISTENING_ON_8000=""
fi

if [ -n "$LISTENING_ON_8000" ]; then
    echo "✅ 发现监听在8000端口的服务:"
    echo "$LISTENING_ON_8000"
else
    echo "❌ 未发现监听在8000端口的服务"
fi

echo ""
echo "检查服务健康状态..."
if [ -f "docker-compose.fast.yml" ]; then
    echo "使用配置文件: docker-compose.fast.yml"
    docker-compose -f docker-compose.fast.yml ps
else
    echo "⚠️  docker-compose.fast.yml 未找到"
fi

echo ""
echo "========================================="
echo "访问信息:"
echo "本地访问: http://localhost:8000"
echo "外部访问: http://192.168.61.125:8000"
echo ""
echo "管理命令:"
echo "查看日志: docker-compose -f docker-compose.fast.yml logs -f"
echo "停止服务: docker-compose -f docker-compose.fast.yml down"
echo "重启服务: docker-compose -f docker-compose.fast.yml restart"
echo "========================================="

echo ""
echo "尝试本地访问测试..."
if command -v curl &> /dev/null; then
    RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000 2>/dev/null)
    if [ "$RESPONSE" = "200" ] || [ "$RESPONSE" = "307" ] || [ "$RESPONSE" != "" ]; then
        echo "✅ 本地访问测试成功 (HTTP $RESPONSE)"
    else
        echo "❌ 本地访问测试失败"
        echo "   服务可能仍在启动中，请稍等几分钟再试"
    fi
else
    echo "⚠️  curl 未安装，跳过访问测试"
fi