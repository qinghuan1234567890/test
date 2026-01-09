"""
本地开发服务器
用于在本地测试 vLLM + 动态 LoRA 功能
"""
import asyncio
import logging
import os
import sys
from contextlib import asynccontextmanager

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 设置环境变量
os.environ["VLLM_ALLOW_RUNTIME_LORA_UPDATING"] = "True"
os.environ["VLLM_DISABLE_USAGE_STATS"] = "1"

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from engine import vLLMEngine, OpenAIvLLMEngine
from utils import JobInput

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 全局引擎实例
vllm_engine = None
openai_engine = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动和关闭时管理引擎生命周期"""
    global vllm_engine, openai_engine

    # 注册 LoRA 插件
    try:
        from hf_lora_resolver import HFLoRAResolver
        from vllm.lora.resolver import LoRAResolverRegistry

        hf_resolver = HFLoRAResolver()
        LoRAResolverRegistry.register_resolver("hf", hf_resolver)
        logger.info("✅ [DevServer] HF LoRA Resolver 已注册")
    except Exception as e:
        logger.warning(f"⚠️  [DevServer] LoRA resolver 注册失败: {e}")

    # 初始化引擎
    logger.info("🚀 [DevServer] 正在初始化 vLLM 引擎...")
    vllm_engine = vLLMEngine()

    # 创建 OpenAI 引擎（延迟初始化）
    openai_engine = OpenAIvLLMEngine(vllm_engine)

    # 在异步上下文中完成初始化
    if not getattr(openai_engine, '_initialized', False):
        logger.info("🔄 [DevServer] 执行延迟初始化...")
        await openai_engine._initialize_engines()

    logger.info("✅ [DevServer] vLLM 引擎初始化完成")

    yield

    # 清理资源
    logger.info("🛑 [DevServer] 正在关闭引擎...")
    del vllm_engine
    del openai_engine
    logger.info("✅ [DevServer] 引擎已关闭")

# 创建 FastAPI 应用
app = FastAPI(
    title="vLLM Dynamic LoRA Server",
    description="支持动态加载 HuggingFace LoRA 的 vLLM 服务器",
    version="1.0.0",
    lifespan=lifespan
)

@app.get("/health")
async def health_check():
    """健康检查端点"""
    return {
        "status": "healthy",
        "engine_initialized": vllm_engine is not None,
        "openai_engine_initialized": openai_engine is not None
    }

@app.get("/v1/models")
async def list_models():
    """列出可用模型"""
    if openai_engine is None:
        return JSONResponse(
            status_code=503,
            content={"error": "Engine not initialized"}
        )

    # 确保引擎已初始化
    await openai_engine.ensure_initialized()

    try:
        models = await openai_engine._handle_model_request()
        return models
    except Exception as e:
        logger.error(f"Error listing models: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"error": str(e)}
        )

@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    """OpenAI Chat Completions 兼容端点"""
    if openai_engine is None:
        return JSONResponse(
            status_code=503,
            content={"error": "Engine not initialized"}
        )

    # 确保引擎已初始化
    await openai_engine.ensure_initialized()

    try:
        # 解析请求
        body = await request.json()

        # 创建 JobInput 对象
        # 注意: JobInput 期望 openai_input 字段包含实际的 OpenAI 请求体
        job_input = JobInput({"openai_input": body})
        job_input.openai_route = "/v1/chat/completions"

        # 生成响应
        if body.get("stream", False):
            # 流式响应
            async def generate_stream():
                async for chunk in openai_engine.generate(job_input):
                    yield chunk

            return StreamingResponse(
                generate_stream(),
                media_type="text/plain"
            )
        else:
            # 非流式响应
            result = []
            async for chunk in openai_engine.generate(job_input):
                result.append(chunk)

            return JSONResponse(content=result[0] if result else {})

    except Exception as e:
        logger.error(f"Error in chat completions: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"error": str(e)}
        )

@app.post("/v1/completions")
async def completions(request: Request):
    """OpenAI Completions 兼容端点"""
    if openai_engine is None:
        return JSONResponse(
            status_code=503,
            content={"error": "Engine not initialized"}
        )

    # 确保引擎已初始化
    await openai_engine.ensure_initialized()

    try:
        # 解析请求
        body = await request.json()

        # 创建 JobInput 对象
        # 注意: JobInput 期望 openai_input 字段包含实际的 OpenAI 请求体
        job_input = JobInput({"openai_input": body})
        job_input.openai_route = "/v1/completions"

        # 生成响应
        if body.get("stream", False):
            # 流式响应
            async def generate_stream():
                async for chunk in openai_engine.generate(job_input):
                    yield chunk

            return StreamingResponse(
                generate_stream(),
                media_type="text/plain"
            )
        else:
            # 非流式响应
            result = []
            async for chunk in openai_engine.generate(job_input):
                result.append(chunk)

            return JSONResponse(content=result[0] if result else {})

    except Exception as e:
        logger.error(f"Error in completions: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"error": str(e)}
        )

if __name__ == "__main__":
    import uvicorn

    # 从环境变量读取配置
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))

    logger.info(f"🚀 [DevServer] 启动本地开发服务器: http://{host}:{port}")
    logger.info(f"📖 [DevServer] API 文档: http://{host}:{port}/docs")
    logger.info(f"💡 [DevServer] 健康检查: http://{host}:{port}/health")

    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info"
    )
