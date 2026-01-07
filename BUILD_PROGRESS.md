# Docker 镜像构建和推送指南

## 📋 当前状态

✅ **Docker 构建已启动**

**镜像名称:** `shenghuanjiuer/custom-worker-vllm:qwen2.5-7b`

**当前进度:** 正在安装系统依赖包...

---

## ⏱️ 预计时间

- **Docker 构建**: 10-20 分钟
- **Docker 推送**: 5-10 分钟 (取决于网络速度)

---

## 🔍 监控构建进度

### 方法 1: 使用监控脚本 (推荐)

```powershell
cd c:\Users\jenni\Downloads\worker-vllm\worker-vllm
.\monitor-build.ps1
```

脚本会自动:
- ✅ 检查构建进度
- ✅ 显示构建完成状态
- ✅ 询问是否推送镜像

### 方法 2: 手动检查

在另一个 PowerShell 窗口运行:

```powershell
# 查看 Docker 镜像
docker images shenghuanjiuer/custom-worker-vllm:qwen2.5-7b

# 查看构建容器
docker ps -a
```

### 方法 3: 查看后台任务

```powershell
# 查看最新的构建输出
Get-Content "C:\Users\jenni\AppData\Local\Temp\claude\c--Users-jenni-Downloads-worker-vllm-worker-vllm\tasks\b67193c.output" -Tail 50
```

---

## 🚀 构建完成后的步骤

### 1. 登录 Docker Hub (首次需要)

```powershell
docker login
```

输入你的 Docker Hub 用户名和密码。

### 2. 推送镜像到 Docker Hub

```powershell
docker push shenghuanjiuer/custom-worker-vllm:qwen2.5-7b
```

### 3. 在 RunPod 创建 Endpoint

#### 3.1 登录 RunPod Console

访问: https://www.runpod.io/console/serverless

#### 3.2 创建新 Endpoint

1. 点击 **"New Endpoint"**
2. 选择 **"Container Image"**
3. 输入镜像地址: `shenghuanjiuer/custom-worker-vllm:qwen2.5-7b`

#### 3.3 配置环境变量

**基础配置:**
```json
{
  "MODEL_NAME": "qwen/qwen2.5-7b-instruct",
  "TRUST_REMOTE_CODE": "true",
  "MAX_MODEL_LEN": "32768",
  "GPU_MEMORY_UTILIZATION": "0.9",
  "MAX_NUM_SEQS": "128"
}
```

**LoRA 配置 (可选):**
```json
{
  "ENABLE_LORA": "true",
  "MAX_LORAS": "8",
  "MAX_LORA_RANK": "16",
  "LORA_MODULES": "[{\"name\":\"lora-chinese\",\"path\":\"/runpod-volume/loras/chinese\"},{\"name\":\"lora-code\",\"path\":\"/runpod-volume/loras/code\"}]"
}
```

#### 3.4 选择 GPU

```
GPU Type: NVIDIA RTX 4000 Ada
GPU Count: 1
Container Disk: 30 GB
Min Replicas: 0
Max Replicas: 3
```

#### 3.5 部署

点击 **"Deploy"** 并等待状态变为 **"Ready"**

---

## ✅ 验证部署

### 1. 获取 Endpoint ID

在 RunPod Console 中复制你的 Endpoint ID

### 2. 测试连接

```python
from openai import OpenAI

client = OpenAI(
    api_key="your_runpod_api_key",
    base_url="https://api.runpod.ai/v2/YOUR_ENDPOINT_ID/openai/v1"
)

# 测试基础模型
response = client.chat.completions.create(
    model="qwen2.5-7b",
    messages=[{"role": "user", "content": "你好"}],
    max_tokens=100
)

print(response.choices[0].message.content)
```

### 3. 测试 LoRA (如果配置了)

```python
# 使用 LoRA
response = client.chat.completions.create(
    model="lora-chinese",  # LoRA 名称
    messages=[{"role": "user", "content": "解释机器学习"}]
)
```

---

## 📊 构建进度说明

### 当前阶段: 安装系统依赖 (约 30% 完成)

Docker 构建包含以下步骤:

1. ✅ **加载构建上下文** (已完成)
2. 🔄 **安装系统依赖** (进行中)
   - apt-get update
   - 安装 python3-pip, build-essential 等
3. ⏳ **安装 Python 依赖** (待进行)
   - pip 安装 requirements.txt
   - 安装 vllm 和其他包
4. ⏳ **复制源代码** (待进行)
   - 复制 src 目录
   - 设置环境变量
5. ⏳ **最终配置** (待进行)
   - 设置 entrypoint
   - 完成构建

---

## 🛠️ 常见问题

### Q1: 构建时间过长?

**正常:** 首次构建需要 10-20 分钟,因为需要下载依赖

**加速:**
- 使用 Docker BuildKit (已启用)
- 确保网络稳定
- 可以暂停后继续

### Q2: 推送镜像失败?

**解决:**
```powershell
# 重新登录
docker login

# 重新推送
docker push shenghuanjiuer/custom-worker-vllm:qwen2.5-7b
```

### Q3: Endpoint 启动失败?

**检查:**
1. 镜像名称是否正确
2. 环境变量是否配置
3. 查看 RunPod 日志

---

## 📝 快速命令参考

```powershell
# 监控构建
.\monitor-build.ps1

# 检查镜像
docker images shenghuanjiuer/custom-worker-vllm:qwen2.5-7b

# 登录 Docker Hub
docker login

# 推送镜像
docker push shenghuanjiuer/custom-worker-vllm:qwen2.5-7b

# 查看镜像大小
docker images shenghuanjiuer/custom-worker-vllm:qwen2.5-7b --format "table {{.Repository}}:{{.Tag}}\t{{.Size}}"
```

---

## 🎉 总结

你的 Docker 镜像正在后台构建中!

**镜像地址:** `shenghuanjiuer/custom-worker-vllm:qwen2.5-7b`

**下一步:**
1. 等待构建完成 (10-20 分钟)
2. 使用 `.\monitor-build.ps1` 监控进度
3. 构建完成后登录 Docker Hub 并推送
4. 在 RunPod 创建 Endpoint 并测试

祝部署顺利! 🚀
