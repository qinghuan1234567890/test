#!/bin/bash
# ============================================================
# RunPod Docker Image Build Script
# Purpose: Build Docker image on RunPod GPU/CPU instances
# ============================================================

set -e  # Exit on error

# ============================================================
# Configuration - Modify as needed
# ============================================================
IMAGE_NAME="shenghuanjiuer/vllm-lora-worker"
DOCKERHUB_USERNAME="shenghuanjiuer"
REPO_URL="https://qinghuan1234567890@github.com/qinghuan1234567890/test.git"
WORK_DIR="/workspace/vllm-build"

# Color output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# ============================================================
# Helper functions
# ============================================================
print_header() {
    echo -e "\n${CYAN}╔═══════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${CYAN}║  $1${NC}"
    echo -e "${CYAN}╚═══════════════════════════════════════════════════════════════╝${NC}\n"
}

print_success() {
    echo -e "${GREEN}[SUCCESS] $1${NC}"
}

print_error() {
    echo -e "${RED}[ERROR] $1${NC}"
}

print_info() {
    echo -e "${YELLOW}[INFO] $1${NC}"
}

print_step() {
    echo -e "${BLUE}[STEP] $1${NC}"
}

# ============================================================
# Welcome message
# ============================================================
clear
cat << "EOF"
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║   RunPod Docker Image Build Script                           ║
║   Purpose: Build vLLM Worker Docker image on RunPod          ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
EOF

echo ""
print_info "Start time: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""

# ============================================================
# Step 1: Environment check
# ============================================================
print_header "Step 1/8: Environment Check"

print_step "Checking OS..."
if [ -f /etc/os-release ]; then
    . /etc/os-release
    print_success "OS: $PRETTY_NAME"
else
    print_error "Cannot detect OS"
    exit 1
fi

print_step "Checking Docker..."
if ! command -v docker &> /dev/null; then
    print_info "Docker not installed, installing..."

    # Update package index
    sudo apt-get update -qq

    # Install Docker
    curl -fsSL https://get.docker.com -o get-docker.sh
    sudo sh get-docker.sh -y

    # Start Docker
    sudo systemctl start docker
    sudo systemctl enable docker

    # Add current user to docker group
    sudo usermod -aG docker $USER

    print_success "Docker installation completed"
    print_info "Please run 'newgrp docker' or relogin for permissions to take effect"
else
    DOCKER_VERSION=$(docker --version | awk '{print $3}' | sed 's/,//')
    print_success "Docker installed: $DOCKER_VERSION"
fi

print_step "Checking disk space..."
DISK_AVAILABLE=$(df -BG /workspace | tail -1 | awk '{print $4}' | sed 's/G//')
if [ "$DISK_AVAILABLE" -lt 20 ]; then
    print_error "Insufficient disk space! Need at least 20GB, available: ${DISK_AVAILABLE}GB"
    print_info "Suggestion: Use larger Container Disk (at least 30GB)"
    exit 1
else
    print_success "Sufficient disk space: ${DISK_AVAILABLE}GB available"
fi

print_step "Checking memory..."
MEM_TOTAL=$(free -g | awk '/^Mem:/{print $2}')
if [ "$MEM_TOTAL" -lt 8 ]; then
    print_info "Low memory: ${MEM_TOTAL}GB (8GB+ recommended)"
else
    print_success "Sufficient memory: ${MEM_TOTAL}GB"
fi

# ============================================================
# Step 2: Login to Docker Hub
# ============================================================
print_header "Step 2/8: Docker Hub Login"

if sudo docker info | grep -q "Username"; then
    DOCKER_USER=$(sudo docker info | grep "Username" | awk '{print $2}')
    print_success "Already logged in to Docker Hub (user: $DOCKER_USER)"
else
    print_info "Please enter Docker Hub credentials:"
    echo ""
    sudo docker login
    print_success "Login successful"
fi

# ============================================================
# Step 3: Prepare working directory
# ============================================================
print_header "Step 3/8: Prepare Working Directory"

if [ -d "$WORK_DIR" ]; then
    print_info "Removing old build directory..."
    rm -rf "$WORK_DIR"
fi

mkdir -p "$WORK_DIR"
cd "$WORK_DIR"
print_success "Working directory: $WORK_DIR"

# ============================================================
# Step 4: Clone code
# ============================================================
print_header "Step 4/8: Fetch Code"

if [ -d "worker-vllm-m" ]; then
    print_info "Code directory exists, updating..."
    cd worker-vllm-m
    git pull
else
    print_info "Cloning code repository..."
    if command -v git &> /dev/null; then
        git clone $REPO_URL
        cd worker-vllm-m
    else
        print_info "Git not installed, installing..."
        sudo apt-get install -y git
        git clone $REPO_URL
        cd worker-vllm-m
    fi
fi

# Show repository info
print_success "Code preparation completed"
git log -1 --oneline

# ============================================================
# Step 5: Cleanup old Docker resources (optional)
# ============================================================
print_header "Step 5/8: Cleanup Old Docker Resources"

read -p "Cleanup old Docker images and cache? This will free disk space (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    print_step "Cleaning unused images..."
    sudo docker image prune -a -f

    print_step "Cleaning build cache..."
    sudo docker builder prune -a -f

    print_step "Cleaning dangling volumes..."
    sudo docker volume prune -f

    print_success "Cleanup completed"

    # Show freed space
    echo ""
    df -h /workspace | tail -1
else
    print_info "Skipping cleanup"
fi

# ============================================================
# Step 6: Build image
# ============================================================
print_header "Step 6/8: Build Docker Image"

print_info "Starting image build..."
print_info "This may take 15-30 minutes, please be patient"
echo ""
print_info "Tips:"
echo "   - You can safely disconnect SSH, build will continue in background"
echo "   - Use 'docker ps' in another terminal to check container status"
echo "   - Use 'docker system df' to check disk usage"
echo ""

START_TIME=$(date +%s)

# Build image
if sudo docker build \
  -t $IMAGE_NAME:latest \
  -t $IMAGE_NAME:$(date +%Y%m%d) \
  --progress=plain \
  . 2>&1 | tee build.log; then

    END_TIME=$(date +%s)
    BUILD_TIME=$((END_TIME - START_TIME))

    echo ""
    print_success "Image build successful!"

    # Calculate build time
    if [ $BUILD_TIME -gt 60 ]; then
        MINUTES=$((BUILD_TIME / 60))
        SECONDS=$((BUILD_TIME % 60))
        print_info "Build time: ${MINUTES} min ${SECONDS} sec"
    else
        print_info "Build time: ${BUILD_TIME} sec"
    fi
else
    echo ""
    print_error "Image build failed!"
    print_info "Check build.log for detailed error information"
    print_info "Common issues:"
    echo "   - Insufficient disk space - Increase Container Disk"
    echo "   - Network issues - Check access to GitHub and Docker Hub"
    echo "   - Dependency conflicts - Check builder/requirements.txt"
    exit 1
fi

# ============================================================
# Step 7: View image information
# ============================================================
print_header "Step 7/8: Image Information"

echo ""
print_step "Image list:"
sudo docker images | grep -E "$IMAGE_NAME|REPOSITORY"

echo ""
print_step "Image details:"
IMAGE_SIZE=$(sudo docker images $IMAGE_NAME:latest --format "{{.Size}}")
IMAGE_ID=$(sudo docker images $IMAGE_NAME:latest --format "{{.ID}}")
echo "   Image ID: $IMAGE_ID"
echo "   Image size: $IMAGE_SIZE"
echo "   Created: $(date '+%Y-%m-%d %H:%M:%S')"

# ============================================================
# Step 8: Push image to Docker Hub
# ============================================================
print_header "Step 8/8: Push to Docker Hub"

read -p "Push image to Docker Hub? (Y/n): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Nn]$ ]]; then
    print_info "Pushing image..."
    print_info "This may take 5-15 minutes, depending on network speed"
    echo ""

    PUSH_START_TIME=$(date +%s)

    # Push latest tag
    print_step "Pushing $IMAGE_NAME:latest..."
    sudo docker push $IMAGE_NAME:latest

    # Push date tag
    DATE_TAG=$(date +%Y%m%d)
    print_step "Pushing $IMAGE_NAME:$DATE_TAG..."
    sudo docker push $IMAGE_NAME:$DATE_TAG

    PUSH_END_TIME=$(date +%s)
    PUSH_TIME=$((PUSH_END_TIME - PUSH_START_TIME))

    if [ $PUSH_TIME -gt 60 ]; then
        MINUTES=$((PUSH_TIME / 60))
        SECONDS=$((PUSH_TIME % 60))
        print_info "Push time: ${MINUTES} min ${SECONDS} sec"
    else
        print_info "Push time: ${PUSH_TIME} sec"
    fi

    echo ""
    print_success "Image successfully pushed to Docker Hub!"
else
    print_info "Skipping push"
fi

# ============================================================
# Completion summary
# ============================================================
print_header "Build Completed!"

echo -e "${GREEN}[SUCCESS] All steps completed${NC}\n"

echo "Image information:"
echo "   - $IMAGE_NAME:latest"
echo "   - $IMAGE_NAME:$DATE_TAG"
echo ""

echo "Next steps:"
echo "   1. Verify image on Docker Hub: https://hub.docker.com/r/$IMAGE_NAME"
echo "   2. Create endpoint on RunPod Serverless"
echo ""

echo "RunPod Serverless endpoint configuration:"
echo "   Container Image: $IMAGE_NAME:latest"
echo "   Container Disk: 20 GB"
echo "   Min Replicas: 0"
echo "   Max Replicas: 3"
echo ""
echo "   Environment Variables:"
echo "   - MODEL_NAME=meta-llama/Llama-3.1-8B"
echo "   - HF_HOME=/workspace/cache"
echo "   - VLLM_ALLOW_RUNTIME_LORA_UPDATING=True"
echo ""

echo "Tips:"
echo "   - Build log saved to: $WORK_DIR/build.log"
echo "   - You can safely terminate this RunPod instance now"
echo "   - Next build will use Docker cache, only takes 2-5 minutes"
echo ""

print_info "Completion time: $(date '+%Y-%m-%d %H:%M:%S')"
