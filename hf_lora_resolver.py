# 实现 HuggingFace LoRAResolver
import os
import shutil
from huggingface_hub import snapshot_download
from vllm.lora.request import LoRARequest
from vllm.lora.resolver import LoRAResolver

class HFLoRAResolver(LoRAResolver):
    def __init__(self):
        self.cache_dir = os.getenv(
            "LORA_CACHE_DIR", "/models/lora_cache"
        )
        os.makedirs(self.cache_dir, exist_ok=True)

    async def resolve_lora(self, base_model_name: str, lora_name: str):
        """
        解析并动态加载 LoRA 适配器

        Args:
            base_model_name: 基座模型名称(如 Qwen/Qwen2.5-0.5B-Instruct)
            lora_name: LoRA 适配器名称(如 shenghuanjiuer/fr-lora-mini)

        Returns:
            LoRARequest: 包含适配器路径和 ID 的请求对象
        """
        print(f"[HFLoRAResolver] 解析 LoRA: base_model={base_model_name}, lora={lora_name}")

        local_path = os.path.join(
            self.cache_dir,
            lora_name.replace("/", "__")
        )

        # 如果本地不存在,从 HuggingFace 下载
        if not os.path.exists(local_path):
            print(f"[HFLoRAResolver] 本地缓存不存在,开始下载: {local_path}")
            snapshot_download(
                repo_id=lora_name,
                local_dir=local_path,
                local_dir_use_symlinks=False,
            )
            print(f"[HFLoRAResolver] 下载完成")
        else:
            print(f"[HFLoRAResolver] 使用本地缓存: {local_path}")

        lora_request = LoRARequest(
            lora_name=lora_name,
            lora_path=local_path,
            lora_int_id=abs(hash(lora_name)) % (2**31),
        )
        print(f"[HFLoRAResolver] 返回 LoRARequest: name={lora_request.lora_name}, path={lora_request.lora_path}, id={lora_request.lora_int_id}")

        return lora_request

# 注册 Resolver（必须在 vLLM 启动前执行）
from vllm.lora.resolver import LoRAResolverRegistry

hf_resolver = HFLoRAResolver()
LoRAResolverRegistry.register_resolver("hf", hf_resolver)
