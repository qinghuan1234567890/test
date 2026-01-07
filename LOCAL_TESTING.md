# 本地测试指南

本项目原本是为 RunPod Serverless 设计的，但也可以在本地运行进行测试。以下是详细的本地运行步骤。

## 前置要求

- Python 3.8+
- CUDA 12.1+ 和 NVIDIA GPU
- 足够的 GPU 内存（至少 16GB 推荐）

## 安装步骤

### 1. 安装依赖

```bash
pip install -r requirements-local.txt
```

### 2. 配置环境变量

复制示例配置文件并根据需要修改：

```bash
cp .env.example .env
```

编辑 `.env` 文件，设置你的模型配置：

```bash
# 必需配置
MODEL_NAME=Qwen/Qwen2.5-7b-instruct  # 替换为你想使用的模型
MAX_MODEL_LEN=4096

# GPU 配置
GPU_MEMORY_UTILIZATION=0.95
TENSOR_PARALLEL_SIZE=1

# 可选：如果模型需要 HuggingFace token
HF_TOKEN=your_huggingface_token_here
```

### 3. 启动本地服务器

```bash
python local_server.py
```

服务器将在 `http://localhost:8000` 启动。

## 测试方法

### 方法 1: 使用提供的测试脚本

在另一个终端窗口运行：

```bash
python local_test.py
```

### 方法 2: 使用 curl 测试

#### 获取模型列表

```bash
curl http://localhost:8000/v1/models
```

#### 聊天补全（非流式）

```bash
curl http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Qwen/Qwen2.5-7b-instruct",
    "messages": [{"role": "user", "content": "你好"}],
    "temperature": 0.7,
    "max_tokens": 100
  }'
```

#### 聊天补全（流式）

```bash
curl http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Qwen/Qwen2.5-7b-instruct",
    "messages": [{"role": "user", "content": "介绍一下人工智能"}],
    "temperature": 0.7,
    "max_tokens": 100,
    "stream": true
  }'
```

### 方法 3: 使用 Python OpenAI 客户端

```python
from openai import OpenAI

client = OpenAI(
    api_key="dummy-key",  # 本地测试不需要真实的 API key
    base_url="http://localhost:8000/v1",
)

# 获取模型列表
models = client.models.list()
print("可用模型:", [model.id for model in models])

# 聊天补全
response = client.chat.completions.create(
    model="Qwen/Qwen2.5-7b-instruct",
    messages=[{"role": "user", "content": "你好，请介绍一下你自己"}],
    temperature=0.7,
    max_tokens=100,
)
print(response.choices[0].message.content)
```

## 与 RunPod 的主要区别

| 特性 | RunPod Serverless | 本地测试 |
|------|------------------|---------|
| URL | `https://api.runpod.ai/v2/<ENDPOINT_ID>/openai/v1` | `http://localhost:8000/v1` |
| API Key | 需要 RunPod API Key | 任意字符串即可 |
| Endpoint ID | 需要拼接在 URL 中 | 不需要 |
| 扩展性 | 自动扩展 | 受限于本地 GPU |

## 使用 LoRA 适配器

如果配置了 LoRA，可以在请求中指定 `lora_name` 参数：

```python
response = client.chat.completions.create(
    model="Qwen/Qwen2.5-7b-instruct",
    messages=[{"role": "user", "content": "测试 LoRA"}],
    lora_name="my-lora-adapter",  # 使用 LoRA 适配器
    temperature=0.7,
    max_tokens=100,
)
```

## 常见问题

### 1. CUDA out of memory

降低 `GPU_MEMORY_UTILIZATION` 或使用更小的模型：

```bash
# 在 .env 文件中
GPU_MEMORY_UTILIZATION=0.8
MODEL_NAME=Qwen/Qwen2.5-1.5b-instruct  # 使用更小的模型
```

### 2. 模型下载慢

设置 HuggingFace 镜像：

```bash
export HF_ENDPOINT=https://hf-mirror.com
```

### 3. 端口被占用

修改启动端口：

```bash
export PORT=8080
python local_server.py
```

然后更新测试脚本中的 `base_url` 为 `http://localhost:8080/v1`

## 健康检查

服务器启动后，可以通过以下命令检查状态：

```bash
curl http://localhost:8000/health
```

应该返回：`{"status":"healthy"}`
