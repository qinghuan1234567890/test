"""
LoRA 适配器管理器
支持启动时加载多个 LoRA,运行时动态选择激活
支持运行时从 HuggingFace 动态加载适配器
"""
import os
import logging
import json
from typing import Dict, List, Optional, Tuple
from vllm.entrypoints.openai.serving_models import LoRAModulePath


class LoRAManager:
    """
    管理多个 LoRA 适配器
    - 完全运行时动态加载，不依赖静态配置
    - 通过请求参数中的 model 参数动态加载 HuggingFace LoRA
    """

    def __init__(self):
        self.available_loras: Dict[str, LoRAModulePath] = {}
        self.loaded_lora_names: List[str] = []

        # 不再在初始化时加载静态 LoRA
        # 完全依赖运行时动态加载
        enable_lora = os.getenv("ENABLE_LORA", "False").lower() == "true"
        if enable_lora:
            logging.info("📦 [LoRA] LoRA 管理器已初始化 (纯动态模式)")
            logging.info("   - 静态加载已禁用，忽略 LORA_MODULES 环境变量")
            logging.info("   - 将通过请求参数动态加载 HuggingFace LoRA")
        else:
            logging.info("📦 [LoRA] LoRA 功能未启用 (ENABLE_LORA=false)")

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

    def validate_lora_request(self, lora_name: str) -> Tuple[bool, str]:
        """
        验证 LoRA 请求
        支持运行时动态加载 HuggingFace 适配器

        Args:
            lora_name: 请求的 LoRA 名称 (可以是 "username/repo-name" 格式)

        Returns:
            (是否有效, 错误消息)
        """
        if lora_name is None:
            return True, ""  # 不使用 LoRA 是有效的

        # 检查是否已经在可用列表中
        if lora_name in self.available_loras:
            return True, ""

        # 检查是否是 HuggingFace 仓库格式 (包含斜杠)
        if "/" in lora_name:
            logging.info(f"🔄 [LoRA] 检测到 HuggingFace LoRA 请求: {lora_name}")
            # 动态注册这个 LoRA
            success, msg = self._register_dynamic_lora(lora_name)
            if success:
                logging.info(f"✅ [LoRA] 成功动态注册: {lora_name}")
                return True, ""
            else:
                return False, f"动态加载 LoRA 失败: {msg}"

        # 不是 HuggingFace 格式且不在列表中
        if not self.available_loras:
            return False, "未配置任何 LoRA 适配器"

        available = ', '.join(self.loaded_lora_names)
        return False, f"LoRA '{lora_name}' 不存在。可用的 LoRA: {available}"

    def _register_dynamic_lora(self, lora_name: str) -> Tuple[bool, str]:
        """
        动态注册 HuggingFace LoRA 适配器

        Args:
            lora_name: HuggingFace 仓库名称 (如 "shenghuanjiuer/fr-lora-mini")

        Returns:
            (是否成功, 消息)
        """
        try:
            # 创建 LoRAModulePath 对象
            # 使用 "hf:" 前缀告诉 vLLM 使用 HuggingFace resolver
            lora = LoRAModulePath(
                name=lora_name,
                path=f"hf:{lora_name}",  # 使用 hf:// 前缀触发自定义 resolver
                base_model_name=None  # 让 vLLM 自动检测
            )

            # 注册到可用列表
            self.available_loras[lora_name] = lora
            self.loaded_lora_names.append(lora_name)

            logging.info(f"📦 [LoRA] 动态注册成功: {lora_name}")
            logging.info(f"   - Resolver path: {lora.path}")

            return True, f"成功注册 LoRA: {lora_name}"

        except Exception as e:
            error_msg = f"注册 LoRA '{lora_name}' 失败: {str(e)}"
            logging.error(f"❌ [LoRA] {error_msg}")
            return False, error_msg

    def clear_dynamic_loras(self):
        """
        清除所有动态加载的 LoRA,保留启动时配置的 LoRA
        (可选功能,用于内存管理)
        """
        initial_count = len(self.available_loras)
        # 这里可以实现 LRU 策略清除动态加载的 LoRA
        # 暂时保留所有已加载的 LoRA
        logging.info(f"🧹 [LoRA] 当前共有 {initial_count} 个 LoRA 已加载")
        pass
