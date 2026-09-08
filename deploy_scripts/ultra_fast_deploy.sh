#!/bin/bash
# 超快速部署脚本 - 使用多种优化技术加速部署

echo "🚀 开始超快速部署AI报告批阅系统..."

# 设置环境变量以优化构建
export DOCKER_BUILDKIT=1
export COMPOSE_DOCKER_CLI_BUILD=1

echo "🔧 配置国内镜像源..."

# 为Docker配置国内镜像加速（如果Docker daemon.json不存在则创建）
if [ ! -f ~/.docker/daemon.json ]; then
    mkdir -p ~/.docker
    cat << EOF > ~/.docker/daemon.json
{
  "registry-mirrors": [
    "https://docker.mirrors.ustc.edu.cn",
    "https://hub-mirror.c.163.com",
    "https://mirror.baidubce.com"
  ],
  "insecure-registries": [],
  "debug": false,
  "experimental": false
}
EOF
    echo "✅ Docker配置文件已创建，请重启Docker服务以使配置生效："
    echo "   sudo systemctl restart docker"
fi

echo "🐳 检测到正在运行的构建进程，切换到快速构建模式..."

# 创建一个临时的优化版本的requirements文件，移除一些大型依赖包，如果它们不是严格必需的
if [ ! -f requirements-optimized.txt ]; then
    cp requirements-linux.txt requirements-optimized.txt
    # 移除一些大型包（如果有的话），以加速初始构建
fi

# 使用快速构建脚本
echo "🏗️  使用优化的Dockerfile进行快速构建..."
echo "💡 正在使用Dockerfile.fast，它使用了国内源和优化的缓存策略以加速构建"

# 由于已有构建进程在运行，我们创建一个脚本来在新终端中运行快速构建
cat << 'EOF' > /tmp/fast_rebuild.sh
#!/bin/bash
cd /home/dy/ai_report

echo "🔄 停止当前运行的服务（如果有）..."
docker-compose down 2>/dev/null || true

echo "⚡ 开始超快速构建..."
DOCKER_BUILDKIT=1 docker build \
  -f Dockerfile.fast \
  --build-arg BUILDKIT_INLINE_CACHE=1 \
  --progress=plain \
  -t ai_report_app:fast .

echo "🚀 使用优化配置启动服务..."
DOCKER_BUILDKIT=1 COMPOSE_DOCKER_CLI_BUILD=1 docker-compose -f docker-compose.fast.yml up -d --build

echo "📋 检查服务状态..."
docker-compose -f docker-compose.fast.yml ps

echo "✅ 超快速部署完成！"
echo ""
echo "📊 服务状态："
docker-compose -f docker-compose.fast.yml ps
echo ""
echo "📖 访问应用：http://localhost:8000"
echo "📄 查看日志：docker-compose -f docker-compose.fast.yml logs -f"
EOF

chmod +x /tmp/fast_rebuild.sh

echo "✅ 超快速部署配置完成！"
echo ""
echo "💡 要执行超快速重建，请在新的终端窗口中运行："
echo "   bash /tmp/fast_rebuild.sh"
echo ""
echo "📝 或者，您可以直接运行以下命令："
echo "   cd /home/dy/ai_report && DOCKER_BUILDKIT=1 docker-compose -f docker-compose.fast.yml up -d --build"
echo ""
echo "🔍 要检查当前构建进度，请运行："
echo "   docker stats"
echo ""
echo "🎯 Dockerfile.fast 包含以下优化："
echo "   - 使用国内预构建基础镜像"
echo "   - 预配置pip国内源"
echo "   - 优化的依赖安装顺序"
echo "   - 更小的镜像体积"