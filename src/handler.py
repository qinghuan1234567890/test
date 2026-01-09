import os
import sys
import runpod
from utils import JobInput
from engine import vLLMEngine, OpenAIvLLMEngine

# ============================================================
# 步骤1: 注册 HuggingFace LoRA Resolver 插件
# 必须在导入任何 vLLM 模块之前执行
# ============================================================
# 设置环境变量启用运行时 LoRA 更新
os.environ["VLLM_ALLOW_RUNTIME_LORA_UPDATING"] = "True"
os.environ["VLLM_DISABLE_USAGE_STATS"] = "1"

# 将项目根目录添加到 Python 路径,确保可以导入 hf_lora_resolver
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 注册 HuggingFace LoRA resolver
try:
    from hf_lora_resolver import HFLoRAResolver
    from vllm.lora.resolver import LoRAResolverRegistry

    hf_resolver = HFLoRAResolver()
    LoRAResolverRegistry.register_resolver("hf", hf_resolver)
    print("✅ [Handler] HF LoRA Resolver 已成功注册")
except ImportError as e:
    print(f"⚠️  [Handler] LoRA resolver 导入失败: {e}")
    print("   将不支持运行时动态加载 HuggingFace LoRA")
except Exception as e:
    print(f"⚠️  [Handler] LoRA resolver 注册失败: {e}")

# ============================================================
# 步骤2: 初始化 vLLM 引擎
# ============================================================
vllm_engine = vLLMEngine()
OpenAIvLLMEngine = OpenAIvLLMEngine(vllm_engine)

async def handler(job):
    job_input = JobInput(job["input"])
    engine = OpenAIvLLMEngine if job_input.openai_route else vllm_engine
    results_generator = engine.generate(job_input)
    async for batch in results_generator:
        yield batch

runpod.serverless.start(
    {
        "handler": handler,
        "concurrency_modifier": lambda x: vllm_engine.max_concurrency,
        "return_aggregate_stream": True,
    }
)