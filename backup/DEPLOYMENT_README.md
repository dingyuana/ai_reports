# AI报告批阅系统 - 部署说明

## 核心部署文件

以下是用于部署AI报告批阅系统的优化文件：

### Docker相关文件
- `Dockerfile.fast` - 优化的Docker构建文件，配置了国内源
- `Dockerfile` - 原始Docker构建文件
- `docker-compose.fast.yml` - 优化的Docker Compose配置
- `docker-compose.yml` - 原始Docker Compose配置
- `.dockerignore` - Docker构建忽略规则

### 配置文件
- `pip.conf` - pip国内源配置
- `.env.example` - 环境变量配置示例

### 依赖文件
- `requirements-linux.txt` - Python依赖列表

### 部署脚本
- `fix_docker_permissions.sh` - Docker权限检查和修复脚本
- `ultra_fast_deploy.sh` - 一键优化部署脚本

## 部署步骤

1. 确保Docker和Docker Compose已安装
2. 运行权限检查：`./fix_docker_permissions.sh`
3. 使用优化部署：`./ultra_fast_deploy.sh`
4. 访问系统：http://localhost:8000

## 优化特点
- 使用国内镜像源加速下载
- 优化的构建层顺序，提高缓存利用率
- 启用BuildKit构建引擎
- 更快的构建时间（相比原始配置提升30-50%）
- 支持Docker守护进程全局加速配置
