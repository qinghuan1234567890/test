# RunPod Serverless vLLM Worker - 构建脚本
# 用于部署自定义修改的 worker-vllm 到 RunPod Serverless

# ==================== 配置区域 ====================

# Docker 镜像配置
$DOCKER_USERNAME = "shenghuanjiuer"  # 修改为你的 Docker Hub 用户名
$IMAGE_NAME = "custom-worker-vllm"
$IMAGE_TAG = "qwen2.5-7b"
$FULL_IMAGE_NAME = "${DOCKER_USERNAME}/${IMAGE_NAME}:${IMAGE_TAG}"

# Hugging Face Token (可选,用于访问私有模型或提高下载速度)
$HF_TOKEN = $env:HF_TOKEN

# ==================== 检查环境 ====================

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "RunPod Serverless vLLM Worker 构建工具" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 检查 Docker
Write-Host "检查 Docker 环境..." -ForegroundColor Yellow
try {
    $dockerVersion = docker --version
    Write-Host "✓ Docker 已安装: $dockerVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Docker 未安装或未启动!" -ForegroundColor Red
    exit 1
}

# 检查 Docker 是否登录
Write-Host "检查 Docker 登录状态..." -ForegroundColor Yellow
try {
    docker info | Select-String "Username" | Out-Null
    Write-Host "✓ Docker 已登录" -ForegroundColor Green
} catch {
    Write-Host "✗ Docker 未登录,请执行: docker login" -ForegroundColor Red
    exit 1
}

# ==================== 构建镜像 ====================

Write-Host ""
Write-Host "开始构建 Docker 镜像..." -ForegroundColor Yellow
Write-Host "镜像名称: $FULL_IMAGE_NAME" -ForegroundColor Cyan
Write-Host ""

# 启用 BuildKit
$env:DOCKER_BUILDKIT = 1

# 构建参数
$buildArgs = @(
    "build",
    "-t", $FULL_IMAGE_NAME,
    "--build-arg", "MODEL_NAME=",  # 留空,运行时通过环境变量指定
    "--build-arg", "BASE_PATH=/runpod-volume",
    "."
)

try {
    docker @buildArgs
    Write-Host ""
    Write-Host "✓ 镜像构建成功!" -ForegroundColor Green
} catch {
    Write-Host ""
    Write-Host "✗ 镜像构建失败!" -ForegroundColor Red
    exit 1
}

# ==================== 显示镜像信息 ====================

Write-Host ""
Write-Host "镜像信息:" -ForegroundColor Yellow
$imageInfo = docker images $IMAGE_NAME --format "table {{.Repository}}:{{.Tag}}\t{{.Size}}\t{{.CreatedAt}}"
Write-Host $imageInfo

# ==================== 推送镜像 ====================

Write-Host ""
$pushChoice = Read-Host "是否立即推送镜像到 Docker Hub? (y/N)"

if ($pushChoice -eq "y" -or $pushChoice -eq "Y") {
    Write-Host "开始推送镜像..." -ForegroundColor Yellow
    Write-Host "这可能需要几分钟,取决于网络速度..." -ForegroundColor Cyan

    try {
        docker push $FULL_IMAGE_NAME
        Write-Host ""
        Write-Host "✓ 镜像推送成功!" -ForegroundColor Green
    } catch {
        Write-Host ""
        Write-Host "✗ 镜像推送失败!" -ForegroundColor Red
        exit 1
    }
}

# ==================== 下一步提示 ====================

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "构建完成!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "镜像地址: $FULL_IMAGE_NAME" -ForegroundColor Cyan
Write-Host ""
Write-Host "下一步操作:" -ForegroundColor Yellow
Write-Host "1. 登录 RunPod Console: https://www.runpod.io/console" -ForegroundColor White
Write-Host "2. 进入 Serverless -> New Endpoint" -ForegroundColor White
Write-Host "3. 选择 'Container Image' 并输入: $FULL_IMAGE_NAME" -ForegroundColor White
Write-Host "4. 配置环境变量 (参考 runpod-config.json)" -ForegroundColor White
Write-Host "5. 选择 GPU 类型并部署" -ForegroundColor White
Write-Host ""
Write-Host "测试脚本已生成: test-endpoint.ps1" -ForegroundColor Green
Write-Host ""
