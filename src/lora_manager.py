"""
LoRA 适配器管理器
支持启动时加载多个 LoRA,运行时动态选择激活
"""
import os
import logging
import json
from typing import Dict, List, Optional
from vllm.entrypoints.openai.serving_models import LoRAModulePath


class LoRAManager:
    """
    管理多个 LoRA 适配器
    - 启动时加载所有配置的 LoRA
    - 运行时根据请求参数动态激活
    """

    def __init__(self):
        self.available_loras: Dict[str, LoRAModulePath] = {}
        self.loaded_lora_names: List[str] = []
        self._load_lora_config()

    def _load_lora_config(self):
        """
        从环境变量加载 LoRA 配置
        """
        enable_lora = os.getenv("ENABLE_LORA", "False").lower() == "true"
        
        if not enable_lora:
            logging.info("📦 LoRA 功能未启用 (ENABLE_LORA=false)")
            return
        
        try:
            lora_modules_json = os.getenv("LORA_MODULES", "[]")
            lora_configs = json.loads(lora_modules_json)

            if not lora_configs:
                logging.info("📦 未配置 LoRA 适配器")
                return

            logging.info(f"🔄 开始加载 {len(lora_configs)} 个 LoRA 适配器...")

            for config in lora_configs:
                try:
                    lora = LoRAModulePath(**config)
                    lora_name = lora.name

                    # 注册 LoRA
                    self.available_loras[lora_name] = lora
                    self.loaded_lora_names.append(lora_name)

                    logging.info(f"  ✅ 成功加载 LoRA: {lora_name}")
                    logging.info(f"     - 路径: {lora.path}")
                    if hasattr(lora, 'base_model_name'):
                        logging.info(f"     - 基础模型: {lora.base_model_name}")

                except Exception as e:
                    logging.error(f"  ❌ 加载 LoRA 失败: {config}")
                    logging.error(f"     错误: {e}")
                    continue

            logging.info(f"✨ LoRA 加载完成! 共加载 {len(self.available_loras)} 个适配器")
            logging.info(f"📋 可用的 LoRA: {', '.join(self.loaded_lora_names)}")

        except json.JSONDecodeError as e:
            logging.error(f"❌ LORA_MODULES JSON 解析失败: {e}")
            logging.info("📝 正确的格式示例: LORA_MODULES='[{\"name\":\"my_lora\",\"path\":\"/path/to/lora\"}]'")
        except Exception as e:
            logging.error(f"❌ LoRA 配置加载失败: {e}")

    def get_lora(self, lora_name: str) -> Optional[LoRAModulePath]:
        """
        获取指定的 LoRA 适配器

        Args:
            lora_name: LoRA 适配器名称

        Returns:
            LoRAModulePath 对象,如果不存在则返回 None
        """
        if lora_name is None:
            return None

        if lora_name not in self.available_loras:
            available = ', '.join(self.loaded_lora_names)
            logging.warning(
                f"⚠️  请求的 LoRA '{lora_name}' 不存在!"
                f"\n   可用的 LoRA: {available}"
            )
            return None

        return self.available_loras[lora_name]

    def list_loras(self) -> List[str]:
        """
        列出所有已加载的 LoRA 名称

        Returns:
            LoRA 名称列表
        """
        return self.loaded_lora_names.copy()

    def get_lora_info(self, lora_name: str = None) -> Dict:
        """
        获取 LoRA 信息

        Args:
            lora_name: LoRA 名称,如果为 None 则返回所有 LoRA 信息

        Returns:
            LoRA 信息字典
        """
        if lora_name is None:
            # 返回所有 LoRA 信息
            return {
                name: {
                    "path": lora.path,
                    "base_model_name": lora.base_model_name if hasattr(lora, 'base_model_name') else None
                }
                for name, lora in self.available_loras.items()
            }

        lora = self.get_lora(lora_name)
        if lora is None:
            return {"error": f"LoRA '{lora_name}' not found"}

        return {
            "name": lora_name,
            "path": lora.path,
            "base_model_name": lora.base_model_name if hasattr(lora, 'base_model_name') else None
        }

    def is_lora_available(self, lora_name: str) -> bool:
        """
        检查 LoRA 是否可用

        Args:
            lora_name: LoRA 名称

        Returns:
            True 如果可用,否则 False
        """
        return lora_name in self.available_loras

    def validate_lora_request(self, lora_name: str) -> tuple[bool, str]:
        """
        验证 LoRA 请求

        Args:
            lora_name: 请求的 LoRA 名称

        Returns:
            (是否有效, 错误消息)
        """
        if lora_name is None:
            return True, ""  # 不使用 LoRA 是有效的

        if not self.available_loras:
            return False, "未配置任何 LoRA 适配器"

        if lora_name not in self.available_loras:
            available = ', '.join(self.loaded_lora_names)
            return False, f"LoRA '{lora_name}' 不存在。可用的 LoRA: {available}"

        return True, ""
