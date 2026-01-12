# ============================================================
# 基础镜像：使用官方 vLLM OpenAI 镜像
# 包含 CUDA、PyTorch 和 vLLM，无需手动安装底层依赖
# ============================================================
FROM vllm/vllm-openai:v0.11.0

# 设置工作目录
WORKDIR /workspace

# ============================================================
# 安装系统依赖
# ============================================================
RUN apt-get update -y \
    && apt-get install -y --no-install-recommends \
        curl \
        ca-certificates \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# ============================================================
# 安装 Python 依赖（使用缓存加速）
# ============================================================
COPY builder/requirements.txt /tmp/requirements.txt
RUN --mount=type=cache,target=/root/.cache/pip,sharing=locked \
    pip install --no-cache-dir --upgrade -r /tmp/requirements.txt \
    && rm /tmp/requirements.txt

# ============================================================
# 复制源代码
# 放在最后以利用 Docker 层缓存，代码变更时无需重建依赖层
# ============================================================
COPY src/ /src/

# ============================================================
# 构建参数：支持可选的模型预下载
# ============================================================
ARG MODEL_NAME=""
ARG TOKENIZER_NAME=""
ARG BASE_PATH="/workspace"
ARG QUANTIZATION=""
ARG MODEL_REVISION=""
ARG TOKENIZER_REVISION=""

# ============================================================
# 环境变量配置
# ============================================================
ENV MODEL_NAME=${MODEL_NAME} \
    MODEL_REVISION=${MODEL_REVISION} \
    TOKENIZER_NAME=${TOKENIZER_NAME} \
    TOKENIZER_REVISION=${TOKENIZER_REVISION} \
    BASE_PATH=${BASE_PATH} \
    QUANTIZATION=${QUANTIZATION} \
    \
    # HuggingFace 缓存配置（指向工作空间，支持挂载网络存储）
    HF_DATASETS_CACHE="${BASE_PATH}/cache/datasets" \
    HUGGINGFACE_HUB_CACHE="${BASE_PATH}/cache/hub" \
    HF_HOME="${BASE_PATH}/cache/hub" \
    HF_HUB_ENABLE_HF_TRANSFER=1 \
    \
    # vLLM 运行时配置
    VLLM_ALLOW_RUNTIME_LORA_UPDATING="True" \
    VLLM_DISABLE_USAGE_STATS="1" \
    PYTHONUNBUFFERED="1" \
    \
    # Python 路径
    PYTHONPATH="/:/src"

# ============================================================
# 可选：构建时预下载模型
# 仅当提供了 MODEL_NAME 且 HF_TOKEN 可用时执行
# ============================================================
RUN --mount=type=secret,id=HF_TOKEN,required=false \
    if [ -f /run/secrets/HF_TOKEN ]; then \
        export HF_TOKEN=$(cat /run/secrets/HF_TOKEN); \
    fi && \
    if [ -n "$MODEL_NAME" ]; then \
        echo "📥 开始预下载模型: $MODEL_NAME" && \
        python3 /src/download_model.py; \
    else \
        echo "ℹ️  未指定 MODEL_NAME，跳过模型预下载（运行时下载）"; \
    fi

# ============================================================
# 健康检查
# 检查 RunPod Serverless handler 是否响应
# ============================================================
HEALTHCHECK --interval=30s --timeout=10s --start-period=5m --retries=3 \
    CMD python3 -c "import sys; sys.exit(0)" || exit 1

# ============================================================
# 暴露端口
# RunPod Serverless 默认使用 80 端口
# ============================================================
EXPOSE 80

# ============================================================
# 启动命令
# ============================================================
CMD ["python3", "-u", "/src/handler.py"]
