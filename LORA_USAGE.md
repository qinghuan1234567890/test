# 多 LoRA 适配器使用指南

## 📖 概述

本功能支持在 RunPod Serverless vLLM Worker 中**动态加载多个 LoRA 适配器**,并在每个请求时选择激活其中一个。

### 核心特性

- ✅ **启动时加载**: 所有 LoRA 在服务启动时加载到内存
- ✅ **运行时切换**: 每个请求可以指定使用哪个 LoRA
- ✅ **灵活配置**: 通过环境变量配置多个 LoRA
- ✅ **自动验证**: 请求时自动验证 LoRA 是否存在

---

## 🚀 快速开始

### 1. 准备 LoRA 模型

将你的 LoRA 模型上传到以下位置之一:
- **HuggingFace Hub**: `username/lora-name`
- **本地路径**: `/runpod-volume/loras/my-lora` (需要网络存储)
- **Docker 镜像内**: `/models/loras/my-lora` (需构建镜像时包含)

### 2. 配置环境变量

在 RunPod Console 中设置 `LORA_MODULES` 环境变量:

```json
[
  {
    "name": "lora-chinese",
    "path": "/models/loras/chinese-qa"
  },
  {
    "name": "lora-code",
    "path": "/models/loras/code-assistant"
  },
  {
    "name": "lora-medical",
    "path": "medical-llm/lora-adapter"
  }
]
```

**环境变量格式:**
```bash
LORA_MODULES=[{"name":"lora1","path":"/path/to/lora1"},{"name":"lora2","path":"lora2-path"}]
```

**参数说明:**
- `name`: LoRA 的唯一标识符 (用于请求时引用)
- `path`: LoRA 模型路径 (HuggingFace ID 或本地路径)

### 3. 启用 LoRA 功能

确保以下环境变量已设置:

```bash
ENABLE_LORA=true           # 启用 LoRA 支持
MAX_LORAS=8                # 最大同时激活的 LoRA 数量
MAX_LORA_RANK=16           # LoRA 最大 rank
LORA_MODULES=[...]         # LoRA 配置 (JSON 数组)
```

---

## 📡 使用示例

### Python OpenAI 客户端

```python
from openai import OpenAI

client = OpenAI(
    api_key="your_runpod_api_key",
    base_url="https://api.runpod.ai/v2/YOUR_ENDPOINT_ID/openai/v1"
)

# 使用基础模型 (无 LoRA)
response = client.chat.completions.create(
    model="qwen2.5-7b",  # 基础模型名称
    messages=[{"role": "user", "content": "你好"}]
)

# 使用 LoRA: lora-chinese
response = client.chat.completions.create(
    model="lora-chinese",  # 直接使用 LoRA 名称
    messages=[{"role": "user", "content": "解释量子力学"}]
)

# 使用 LoRA: lora-code
response = client.chat.completions.create(
    model="lora-code",     # 切换到代码 LoRA
    messages=[{"role": "user", "content": "写一个快速排序算法"}]
)
```

### cURL 请求

```bash
# 使用基础模型
curl https://api.runpod.ai/v2/YOUR_ENDPOINT_ID/openai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_RUNPOD_API_KEY" \
  -d '{
    "model": "qwen2.5-7b",
    "messages": [{"role": "user", "content": "Hello!"}]
  }'

# 使用 LoRA: lora-chinese
curl https://api.runpod.ai/v2/YOUR_ENDPOINT_ID/openai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_RUNPOD_API_KEY" \
  -d '{
    "model": "lora-chinese",
    "messages": [{"role": "user", "content": "介绍Python"}]
  }'
```

### RunPod 原生格式 (带 lora_name 参数)

```json
{
  "input": {
    "lora_name": "lora-code",
    "messages": [
      {"role": "user", "content": "写一个React组件"}
    ],
    "sampling_params": {
      "temperature": 0.7,
      "max_tokens": 512
    }
  }
}
```

---

## 🔧 高级配置

### 多 LoRA 配置示例

#### 场景 1: 垂直领域 LoRA

```json
{
  "LORA_MODULES": [
    {"name": "medical", "path": "/models/loras/medical-qa"},
    {"name": "legal", "path": "/models/loras/legal-assistant"},
    {"name": "finance", "path": "/models/loras/finance-advisor"}
  ]
}
```

#### 场景 2: 多语言 LoRA

```json
{
  "LORA_MODULES": [
    {"name": "zh-cn", "path": "/models/loras/chinese-sft"},
    {"name": "es-es", "path": "/models/loras/spanish-sft"},
    {"name": "fr-fr", "path": "/models/loras/french-sft"}
  ]
}
```

#### 场景 3: 任务特定 LoRA

```json
{
  "LORA_MODULES": [
    {"name": "summarizer", "path": "/models/loras/summarization"},
    {"name": "translator", "path": "/models/loras/translation"},
    {"name": "coder", "path": "/models/loras/code-generation"}
  ]
}
```

### LoRA 性能优化

```bash
# 增加 GPU 内存利用率
GPU_MEMORY_UTILIZATION=0.95

# 启用前缀缓存 (适合重复查询)
ENABLE_PREFIX_CACHING=true

# 增加批处理大小
MAX_NUM_SEQS=128

# CPU 缓存未使用的 LoRA
MAX_CPU_LORAS=4
```

---

## 📊 监控和调试

### 查看可用的 LoRA

```python
from openai import OpenAI

client = OpenAI(
    api_key="your_runpod_api_key",
    base_url="https://api.runpod.ai/v2/YOUR_ENDPOINT_ID/openai/v1"
)

# 列出所有模型 (包括 LoRA)
models = client.models.list()
for model in models:
    print(model.id)
```

**输出示例:**
```
qwen2.5-7b
lora-chinese
lora-code
lora-medical
```

### 日志分析

启动时会看到类似日志:

```
🔄 开始加载 3 个 LoRA 适配器...
  ✅ 成功加载 LoRA: lora-chinese
     - 路径: /models/loras/chinese-qa
  ✅ 成功加载 LoRA: lora-code
     - 路径: /models/loras/code-assistant
  ✅ 成功加载 LoRA: lora-medical
     - 路径: /models/loras/medical-llm
✨ LoRA 加载完成! 共加载 3 个适配器
📋 可用的 LoRA: lora-chinese, lora-code, lora-medical
```

请求时会看到:

```
🎯 使用 LoRA: lora-code
```

---

## ⚠️ 常见问题

### Q1: LoRA 加载失败

**错误:** `❌ 加载 LoRA 失败`

**解决方案:**
1. 检查 LoRA 路径是否正确
2. 确认 LoRA 文件完整性
3. 检查 HuggingFace token (如果访问私有模型)
4. 查看容器日志获取详细错误信息

### Q2: 请求时 LoRA 不可用

**错误:** `LoRA 'xxx' 不存在`

**解决方案:**
1. 确认 LoRA 名称拼写正确 (区分大小写)
2. 检查 `LORA_MODULES` 环境变量配置
3. 使用 `/v1/models` 端点查看可用 LoRA

### Q3: 内存不足

**错误:** `CUDA out of memory`

**解决方案:**
1. 减少 `GPU_MEMORY_UTILIZATION` (如 0.85)
2. 减少 `MAX_LORAS` 数量
3. 启用 `MAX_CPU_LORAS` 将部分 LoRA 卸载到 CPU
4. 使用更小的基础模型

### Q4: 性能问题

**优化建议:**
1. 使用量化 LoRA (AWQ/GPTQ)
2. 启用 `ENABLE_PREFIX_CACHING=true`
3. 增加 `MAX_NUM_SEQS` 批处理大小
4. 考虑使用单 LoRA (如果不需要切换)

---

## 🎯 最佳实践

### 1. LoRA 命名规范

```
lora-{domain}-{task}
lora-chinese-qa
lora-code-python
lora-medical-diagnosis
```

### 2. 路径组织

```
/models/loras/
├── chinese/
│   ├── qa/
│   └── chat/
├── code/
│   ├── python/
│   └── javascript/
└── medical/
    └── general/
```

### 3. 环境变量管理

创建 `.env` 文件:

```bash
ENABLE_LORA=true
MAX_LORAS=8
MAX_LORA_RANK=16
LORA_MODULES=[
  {"name":"lora1","path":"path1"},
  {"name":"lora2","path":"path2"}
]
```

### 4. 测试策略

部署前测试每个 LoRA:

```python
test_loras = ["lora-chinese", "lora-code", "lora-medical"]

for lora in test_loras:
    response = client.chat.completions.create(
        model=lora,
        messages=[{"role": "user", "content": "测试"}],
        max_tokens=10
    )
    print(f"{lora}: ✅" if response else f"{lora}: ❌")
```

---

## 📚 相关资源

- [vLLM LoRA 文档](https://docs.vllm.ai/en/latest/serving/lora.html)
- [LoRA 论文](https://arxiv.org/abs/2106.09685)
- [RunPod Serverless 文档](https://docs.runpod.io/serverless)

---

## 📝 更新日志

### v1.0.0 (2025-01-07)
- ✨ 初始版本
- ✅ 支持多 LoRA 动态加载
- ✅ 请求时动态选择 LoRA
- ✅ LoRA 验证和错误处理
- ✅ 完整的日志记录
