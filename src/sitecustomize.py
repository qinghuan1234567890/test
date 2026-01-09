# sitecustomize.py
from vllm.lora.resolver import LoRAResolverRegistry
from hf_lora_resolver import HFLoRAResolver

LoRAResolverRegistry.register_resolver("hf", HFLoRAResolver())
print("[sitecustomize] HF LoRAResolver registered")
