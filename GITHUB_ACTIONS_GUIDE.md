# GitHub Actions Docker 构建配置指南

## 📋 操作步骤总结

### 第一步：配置 GitHub Secrets

1. **进入 GitHub 仓库设置**
   - 打开你的仓库页面
   - 点击 `Settings` → `Secrets and variables` → `Actions`
   - 点击 `New repository secret`

2. **添加 Docker Hub 凭据**

   需要添加以下两个 Secrets：

   | Secret 名称 | 说明 | 获取方式 |
   |------------|------|----------|
   | `DOCKER_USERNAME` | Docker Hub 用户名 | 你的 Docker Hub 用户名 |
   | `DOCKER_PASSWORD` | Docker Hub 密码/访问令牌 | [创建访问令牌](https://docs.docker.com/security/for-developers/access-tokens/) |

   **创建 Docker Hub 访问令牌**：
   - 登录 [Docker Hub](https://hub.docker.com/)
   - 点击右上角头像 → `Account Settings` → `Security`
   - 点击 `New Access Token`
   - 输入令牌描述（如 `GitHub Actions`）
   - 权限选择 `Read & Write`
   - 复制生成的令牌（只显示一次！）

---

### 第二步：修改 Docker 镜像名称（可选）

如果 `shenghuanjiuer` 不是你的 Docker Hub 用户名，需要修改：

**文件位置**：`.github/workflows/build-docker.yml`

**修改内容**：
```yaml
env:
  # 改成你的 Docker Hub 用户名
  DOCKER_IMAGE: 你的用户名/vllm-lora-worker
```

---

### 第三步：推送代码触发构建

**方式 1：推送到 main 分支**
```bash
git add .
git commit -m "添加 Docker 自动构建工作流"
git push origin main
```

**方式 2：手动触发**
1. 进入 GitHub 仓库
2. 点击 `Actions` 标签
3. 选择 `Build and Push Docker Image` 工作流
4. 点击 `Run workflow` 按钮

---

### 第四步：查看构建进度

1. **进入 Actions 页面**
   - 仓库页面点击 `Actions` 标签

2. **查看构建日志**
   - 点击最新的 `Build and Push Docker Image` 运行记录
   - 点击 `build` job 查看详细日志
   - 构建时间约 10-20 分钟

3. **构建成功后**
   - 镜像自动推送到 Docker Hub
   - 可以在 [Docker Hub](https://hub.docker.com/) 查看镜像

---

## 🏷️ 镜像标签说明

工作流会自动生成以下标签：

| 触发事件 | 生成的标签 | 示例 |
|---------|-----------|------|
| 推送到 `main` 分支 | `latest` | `shenghuanjiuer/vllm-lora-worker:latest` |
| 推送到其他分支 | 分支名 | `shenghuanjiuer/vllm-lora-worker:dev` |
| 创建标签 `v1.0.0` | `v1.0.0`, `v1.0` | `shenghuanjiuer/vllm-lora-worker:v1.0.0` |
| Pull Request | `pr-123` | 仅构建不推送 |

---

## 🔧 使用构建好的镜像

### 在 RunPod Serverless 使用

1. **创建端点时**：
   - Container Image: `shenghuanjiuer/vllm-lora-worker:latest`
   - 或使用特定版本：`shenghuanjiuer/vllm-lora-worker:v1.0.0`

2. **本地测试镜像**：
```bash
docker pull shenghuanjiuer/vllm-lora-worker:latest

docker run -it --rm \
  -p 8080:80 \
  -e MODEL_NAME="meta-llama/Llama-3.1-8B" \
  -v $(pwd)/cache:/workspace/cache \
  --gpus all \
  shenghuanjiuer/vllm-lora-worker:latest
```

---

## 📊 工作流特性

### ✅ 已启用功能

1. **自动缓存**
   - 使用 GitHub Actions 缓存加速构建
   - 后续构建只需 2-5 分钟

2. **多标签支持**
   - 自动生成语义化版本标签
   - main 分支自动打 `latest` 标签

3. **PR 预构建**
   - Pull Request 只构建不推送
   - 用于验证镜像能否成功构建

4. **手动触发**
   - 可在 GitHub 界面手动运行
   - 无需推送代码

---

## ⚙️ 高级配置

### 构建时预下载模型

如果想在构建时就把模型打包进镜像：

**修改**：`.github/workflows/build-docker.yml`

```yaml
- name: Build and push Docker image
  uses: docker/build-push-action@v5
  with:
    context: .
    build-args: |
      # 添加这行预下载模型
      MODEL_NAME=meta-llama/Llama-3.1-8B
```

**注意**：需要在 GitHub Secrets 中添加 `HF_TOKEN`。

---

### 使用 GitHub Container Registry（替代 Docker Hub）

**优势**：
- 私有仓库免费
- 与 GitHub 集成更好

**修改步骤**：

1. **取消注释工作流中的 GCR 部分**
2. **修改环境变量**：
   ```yaml
   env:
     DOCKER_IMAGE: ghcr.io/你的用户名/vllm-lora-worker
   ```

3. **不需要添加 Secrets**（使用自动的 `GITHUB_TOKEN`）

---

## 🐛 故障排查

### 问题 1：构建失败 - 认证错误

**错误信息**：`unauthorized: authentication required`

**解决**：
- 检查 `DOCKER_USERNAME` 和 `DOCKER_PASSWORD` 是否正确
- 确认 Docker Hub 令牌权限为 `Read & Write`

---

### 问题 2：构建失败 - 超时

**错误信息**：`context deadline exceeded`

**解决**：
- 检查网络连接
- 使用 GitHub Actions 缓存（已启用）

---

### 问题 3：镜像推送成功但无法拉取

**检查清单**：
1. 镜像名称是否正确（用户名/仓库名）
2. Docker Hub 仓库是否为公开（Public）
3. 本地是否已登录 Docker Hub

```bash
# 检查是否能登录
docker login
# 输入用户名和密码

# 测试拉取
docker pull shenghuanjiuer/vllm-lora-worker:latest
```

---

## 📝 总结

### ✅ 你需要做的

1. **配置 Secrets**（一次性）
   - `DOCKER_USERNAME`
   - `DOCKER_PASSWORD`

2. **修改镜像名称**（如果需要）
   - 改成你的 Docker Hub 用户名

3. **推送代码**
   ```bash
   git add .github/workflows/build-docker.yml
   git commit -m "添加 Docker 自动构建"
   git push origin main
   ```

### ✅ GitHub Actions 自动做的

- 每次推送到 `main` 自动构建
- 构建成功自动推送到 Docker Hub
- 生成多个标签（`latest`、分支名、版本号）

### 🎯 下一步

构建完成后，在 RunPod Serverless 创建端点时使用：
```
Container Image: shenghuanjiuer/vllm-lora-worker:latest
```

---

## 📞 需要帮助？

如果遇到问题，检查：
1. GitHub Actions 日志（Actions 标签页）
2. Docker Hub 镜像页面
3. 本地 Docker 登录状态
