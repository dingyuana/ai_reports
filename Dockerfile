# 使用官方 Python 3.12 slim 作为基础镜像
FROM python:3.12-slim

# 设置国内 Debian 源
RUN if [ -f /etc/apt/sources.list ]; then \
    sed -i 's|http://deb.debian.org|http://mirrors.tuna.tsinghua.edu.cn|g' /etc/apt/sources.list && \
    sed -i 's|http://security.debian.org|http://mirrors.tuna.tsinghua.edu.cn/debian-security|g' /etc/apt/sources.list; \
    else \
    echo "deb http://mirrors.tuna.tsinghua.edu.cn/debian/ bookworm main contrib non-free" > /etc/apt/sources.list && \
    echo "deb http://mirrors.tuna.tsinghua.edu.cn/debian/ bookworm-updates main contrib non-free" >> /etc/apt/sources.list && \
    echo "deb http://mirrors.tuna.tsinghua.edu.cn/debian-security bookworm-security main contrib non-free" >> /etc/apt/sources.list; \
    fi

# 安装依赖工具（分离安装以更好利用缓存）
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ \
    libssl-dev libffi-dev \
    cargo \
    poppler-utils \
    libreoffice \
    fonts-wqy-microhei fonts-wqy-zenhei \
 && rm -rf /var/lib/apt/lists/*

# 创建非 root 用户
RUN useradd -m appuser

# 设置工作目录
WORKDIR /app

# 创建临时目录（后续用 tmpfs 覆盖）
RUN mkdir -p /app/tmp && chown -R appuser /app

# 复制依赖文件（使用 --chown 参数设置权限）
COPY --chown=appuser:appuser requirements-linux.txt requirements.txt ./

# 创建pip配置文件
RUN mkdir -p /root/.pip && \
    echo "[global]" > /root/.pip/pip.conf && \
    echo "index-url = https://pypi.tuna.tsinghua.edu.cn/simple" >> /root/.pip/pip.conf && \
    echo "trusted-host = pypi.tuna.tsinghua.edu.cn" >> /root/.pip/pip.conf && \
    echo "timeout = 120" >> /root/.pip/pip.conf

# 使用国内 pip 源安装依赖（加 --default-timeout 提升构建稳定性）
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements-linux.txt

# 复制pip配置文件
COPY --chown=appuser:appuser pip.conf /etc/pip.conf

# 复制应用代码（使用 --chown 参数设置权限）
COPY --chown=appuser:appuser . .

# 设置环境变量（让程序能直接找到临时目录）
ENV TMP_DIR=/app/tmp
ENV PORT=8000

# 暴露端口
EXPOSE 8000

# 以非 root 用户运行，提高安全性
USER appuser

# 启动应用
CMD ["python", "-c", "from api_server import app; import uvicorn; import os; port = int(os.getenv('PORT', 8000)); uvicorn.run(app, host='0.0.0.0', port=port)"]
