import os
import logging
import json
import asyncio

from dotenv import load_dotenv
from typing import AsyncGenerator, Optional
import time

from vllm import AsyncLLMEngine
from vllm.entrypoints.logger import RequestLogger
from vllm.entrypoints.openai.serving_chat import OpenAIServingChat
from vllm.entrypoints.openai.serving_completion import OpenAIServingCompletion
from vllm.entrypoints.openai.protocol import ChatCompletionRequest, CompletionRequest, ErrorResponse
from vllm.entrypoints.openai.serving_models import BaseModelPath, OpenAIServingModels


from utils import DummyRequest, JobInput, BatchSize, create_error_response
from constants import DEFAULT_MAX_CONCURRENCY, DEFAULT_BATCH_SIZE, DEFAULT_BATCH_SIZE_GROWTH_FACTOR, DEFAULT_MIN_BATCH_SIZE
from tokenizer import TokenizerWrapper
from engine_args import get_engine_args
from lora_manager import LoRAManager

class vLLMEngine:
    def __init__(self, engine = None):
        load_dotenv() # For local development
        self.engine_args = get_engine_args()
        logging.info(f"Engine args: {self.engine_args}")
        
        # Initialize vLLM engine first
        self.llm = self._initialize_llm() if engine is None else engine.llm
        
        # Only create custom tokenizer wrapper if not using mistral tokenizer mode
        # For mistral models, let vLLM handle tokenizer initialization
        if self.engine_args.tokenizer_mode != 'mistral':
            self.tokenizer = TokenizerWrapper(self.engine_args.tokenizer or self.engine_args.model, 
                                              self.engine_args.tokenizer_revision, 
                                              self.engine_args.trust_remote_code)
        else:
            # For mistral models, we'll get the tokenizer from vLLM later
            self.tokenizer = None
            
        self.max_concurrency = int(os.getenv("MAX_CONCURRENCY", DEFAULT_MAX_CONCURRENCY))
        self.default_batch_size = int(os.getenv("DEFAULT_BATCH_SIZE", DEFAULT_BATCH_SIZE))
        self.batch_size_growth_factor = int(os.getenv("BATCH_SIZE_GROWTH_FACTOR", DEFAULT_BATCH_SIZE_GROWTH_FACTOR))
        self.min_batch_size = int(os.getenv("MIN_BATCH_SIZE", DEFAULT_MIN_BATCH_SIZE))

    def _get_tokenizer_for_chat_template(self):
        """Get tokenizer for chat template application"""
        if self.tokenizer is not None:
            return self.tokenizer
        else:
            # For mistral models, get tokenizer from vLLM engine
            # This is a fallback - ideally chat templates should be handled by vLLM directly
            try:
                from transformers import AutoTokenizer
                tokenizer = AutoTokenizer.from_pretrained(
                    self.engine_args.tokenizer or self.engine_args.model,
                    revision=self.engine_args.tokenizer_revision or "main",
                    trust_remote_code=self.engine_args.trust_remote_code
                )
                # Create a minimal wrapper
                class MinimalTokenizerWrapper:
                    def __init__(self, tokenizer):
                        self.tokenizer = tokenizer
                        self.custom_chat_template = os.getenv("CUSTOM_CHAT_TEMPLATE")
                        self.has_chat_template = bool(self.tokenizer.chat_template) or bool(self.custom_chat_template)
                        if self.custom_chat_template and isinstance(self.custom_chat_template, str):
                            self.tokenizer.chat_template = self.custom_chat_template
                    
                    def apply_chat_template(self, input):
                        if isinstance(input, list):
                            if not self.has_chat_template:
                                raise ValueError(
                                    "Chat template does not exist for this model, you must provide a single string input instead of a list of messages"
                                )
                        elif isinstance(input, str):
                            input = [{"role": "user", "content": input}]
                        else:
                            raise ValueError("Input must be a string or a list of messages")
                        
                        return self.tokenizer.apply_chat_template(
                            input, tokenize=False, add_generation_prompt=True
                        )
                
                return MinimalTokenizerWrapper(tokenizer)
            except Exception as e:
                logging.error(f"Failed to create fallback tokenizer: {e}")
                raise e

    def dynamic_batch_size(self, current_batch_size, batch_size_growth_factor):
        return min(current_batch_size*batch_size_growth_factor, self.default_batch_size)
                           
    async def generate(self, job_input: JobInput):
        try:
            async for batch in self._generate_vllm(
                llm_input=job_input.llm_input,
                validated_sampling_params=job_input.sampling_params,
                batch_size=job_input.max_batch_size,
                stream=job_input.stream,
                apply_chat_template=job_input.apply_chat_template,
                request_id=job_input.request_id,
                batch_size_growth_factor=job_input.batch_size_growth_factor,
                min_batch_size=job_input.min_batch_size
            ):
                yield batch
        except Exception as e:
            yield {"error": create_error_response(str(e)).model_dump()}

    async def _generate_vllm(self, llm_input, validated_sampling_params, batch_size, stream, apply_chat_template, request_id, batch_size_growth_factor, min_batch_size: str) -> AsyncGenerator[dict, None]:
        if apply_chat_template or isinstance(llm_input, list):
            tokenizer_wrapper = self._get_tokenizer_for_chat_template()
            llm_input = tokenizer_wrapper.apply_chat_template(llm_input)
        results_generator = self.llm.generate(llm_input, validated_sampling_params, request_id)
        n_responses, n_input_tokens, is_first_output = validated_sampling_params.n, 0, True
        last_output_texts, token_counters = ["" for _ in range(n_responses)], {"batch": 0, "total": 0}

        batch = {
            "choices": [{"tokens": []} for _ in range(n_responses)],
        }
        
        max_batch_size = batch_size or self.default_batch_size
        batch_size_growth_factor, min_batch_size = batch_size_growth_factor or self.batch_size_growth_factor, min_batch_size or self.min_batch_size
        batch_size = BatchSize(max_batch_size, min_batch_size, batch_size_growth_factor)
    

        async for request_output in results_generator:
            if is_first_output:  # Count input tokens only once
                n_input_tokens = len(request_output.prompt_token_ids)
                is_first_output = False

            for output in request_output.outputs:
                output_index = output.index
                token_counters["total"] += 1
                if stream:
                    new_output = output.text[len(last_output_texts[output_index]):]
                    batch["choices"][output_index]["tokens"].append(new_output)
                    token_counters["batch"] += 1

                    if token_counters["batch"] >= batch_size.current_batch_size:
                        batch["usage"] = {
                            "input": n_input_tokens,
                            "output": token_counters["total"],
                        }
                        yield batch
                        batch = {
                            "choices": [{"tokens": []} for _ in range(n_responses)],
                        }
                        token_counters["batch"] = 0
                        batch_size.update()

                last_output_texts[output_index] = output.text

        if not stream:
            for output_index, output in enumerate(last_output_texts):
                batch["choices"][output_index]["tokens"] = [output]
            token_counters["batch"] += 1

        if token_counters["batch"] > 0:
            batch["usage"] = {"input": n_input_tokens, "output": token_counters["total"]}
            yield batch

    def _initialize_llm(self):
        try:
            start = time.time()
            engine = AsyncLLMEngine.from_engine_args(self.engine_args)
            end = time.time()
            logging.info(f"Initialized vLLM engine in {end - start:.2f}s")
            return engine
        except Exception as e:
            logging.error("Error initializing vLLM engine: %s", e)
            raise e


class OpenAIvLLMEngine(vLLMEngine):
    def __init__(self, vllm_engine):
        super().__init__(vllm_engine)
        self.served_model_name = os.getenv("OPENAI_SERVED_MODEL_NAME_OVERRIDE") or self.engine_args.model
        self.response_role = os.getenv("OPENAI_RESPONSE_ROLE") or "assistant"

        # 使用新的 LoRA 管理器
        self.lora_manager = LoRAManager()
        self.lora_adapters = self.lora_manager.available_loras
        logging.info("使用纯动态 LoRA 管理器")

        # 检查是否已有运行中的事件循环
        try:
            asyncio.get_running_loop()
            # 如果有运行中的循环，说明在异步环境中（如 FastAPI lifespan）
            # 需要延迟初始化
            logging.info("检测到运行中的事件循环，将延迟初始化 OpenAI 引擎")
            self._initialized = False
        except RuntimeError:
            # 没有运行中的循环，可以安全初始化（如 handler.py 的同步环境）
            logging.info("同步环境，立即初始化 OpenAI 引擎")
            asyncio.run(self._initialize_engines())
            self._initialized = True

        # Handle both integer and boolean string values for RAW_OPENAI_OUTPUT
        raw_output_env = os.getenv("RAW_OPENAI_OUTPUT", "1")
        if raw_output_env.lower() in ('true', 'false'):
            self.raw_openai_output = raw_output_env.lower() == 'true'
        else:
            self.raw_openai_output = bool(int(raw_output_env))

    async def _initialize_engines(self):
        """初始化 OpenAI 兼容的引擎组件"""
        self.model_config = await self.llm.get_model_config()
        self.base_model_paths = [
            BaseModelPath(name=self.engine_args.model, model_path=self.engine_args.model)
        ]

        # 从 LoRA 管理器获取 LoRA 列表
        # 在纯动态模式下，启动时可能为空，这是正常的
        lora_list = list(self.lora_manager.available_loras.values())

        if lora_list:
            logging.info(f"初始化 {len(lora_list)} 个预配置的 LoRA")
        else:
            logging.info("纯动态模式：启动时无预配置 LoRA，将在运行时动态加载")

        # 创建 OpenAIServingModels，传入空列表也是可以的
        self.serving_models = OpenAIServingModels(
            engine_client=self.llm,
            model_config=self.model_config,
            base_model_paths=self.base_model_paths,
            lora_modules=lora_list,  # 可以为空列表
        )

        # 尝试初始化静态 LoRA（如果有配置的话）
        if lora_list:
            try:
                await self.serving_models.init_static_loras()
                available_lora_names = list(self.lora_manager.available_loras.keys())
                logging.info(f"成功初始化静态 LoRA: {available_lora_names}")
            except Exception as e:
                logging.error(f"静态 LoRA 初始化失败: {e}")
                logging.warning("部分 LoRA 可能不可用")
        else:
            logging.info("跳过静态 LoRA 初始化（纯动态模式）")

        # Get chat template from vLLM tokenizer if available
        chat_template = None
        if self.tokenizer and hasattr(self.tokenizer, 'tokenizer'):
            chat_template = self.tokenizer.tokenizer.chat_template

        self.chat_engine = OpenAIServingChat(
            engine_client=self.llm,
            model_config=self.model_config,
            models=self.serving_models,
            response_role=self.response_role,
            request_logger=None,
            chat_template=chat_template,
            chat_template_content_format="auto",
            reasoning_parser=os.getenv('REASONING_PARSER', "") or None,
            enable_auto_tools=os.getenv('ENABLE_AUTO_TOOL_CHOICE', 'false').lower() == 'true',
            tool_parser=os.getenv('TOOL_CALL_PARSER', "") or None,
            enable_prompt_tokens_details=False
        )
        self.completion_engine = OpenAIServingCompletion(
            engine_client=self.llm,
            model_config=self.model_config,
            models=self.serving_models,
            request_logger=None,
        )

        # 标记初始化完成
        self._initialized = True
        logging.info("OpenAI 引擎初始化完成")

    async def ensure_initialized(self):
        """确保引擎已初始化（用于延迟初始化场景）"""
        if not getattr(self, '_initialized', False):
            logging.info("执行延迟初始化...")
            await self._initialize_engines()
    
    async def generate(self, openai_request: JobInput):
        if openai_request.openai_route == "/v1/models":
            yield await self._handle_model_request()
        elif openai_request.openai_route in ["/v1/chat/completions", "/v1/completions"]:
            async for response in self._handle_chat_or_completion_request(openai_request):
                yield response
        else:
            yield create_error_response("Invalid route").model_dump()
    
    async def _handle_model_request(self):
        models = await self.serving_models.show_available_models()
        return models.model_dump()
    
    async def _handle_chat_or_completion_request(self, openai_request: JobInput):
        if openai_request.openai_route == "/v1/chat/completions":
            request_class = ChatCompletionRequest
            generator_function = self.chat_engine.create_chat_completion
        elif openai_request.openai_route == "/v1/completions":
            request_class = CompletionRequest
            generator_function = self.completion_engine.create_completion

        # 验证 LoRA 请求 - 支持运行时动态加载 HuggingFace 适配器
        model_name = openai_request.openai_input.get("model")

        # 检查 model 参数是否是 LoRA 请求
        # 判断标准: 1) 在 available_loras 中,或 2) 包含 "/" (HuggingFace 格式)
        if model_name:
            is_lora_request = (
                model_name in self.lora_manager.available_loras or  # 已注册的 LoRA
                "/" in model_name  # HuggingFace 格式 (如 "username/repo-name")
            )

            if is_lora_request:
                is_valid, error_msg = self.lora_manager.validate_lora_request(model_name)
                if not is_valid:
                    yield create_error_response(f"LoRA 请求无效: {error_msg}").model_dump()
                    return
                logging.info(f"🎯 使用 LoRA: {model_name}")

        try:
            request = request_class(
                **openai_request.openai_input
            )
            logging.info(f"Request created successfully. Route: {openai_request.openai_route}, Model: {openai_request.openai_input.get('model')}")
        except Exception as e:
            logging.error(f"Failed to create request: {e}. Route: {openai_request.openai_route}, Input: {openai_request.openai_input}")
            yield create_error_response(str(e)).model_dump()
            return
        
        dummy_request = DummyRequest()
        
        try:
            logging.info(f"Calling generator function. Route: {openai_request.openai_route}, Model: {openai_request.openai_input.get('model')}, Stream: {openai_request.openai_input.get('stream')}")
            response_generator = await generator_function(request, raw_request=dummy_request)
            logging.info(f"Generator function called successfully. Response type: {type(response_generator)}")
        except Exception as e:
            logging.error(f"Error calling generator function: {e}", exc_info=True)
            logging.error(f"Error details - Route: {openai_request.openai_route}, Model: {openai_request.openai_input.get('model')}")
            import traceback
            logging.error(f"Full traceback:\n{traceback.format_exc()}")
            yield create_error_response(f"Generator function failed: {str(e)}").model_dump()
            return

        if not openai_request.openai_input.get("stream") or isinstance(response_generator, ErrorResponse):
            yield response_generator.model_dump()
        else:
            batch = []
            batch_token_counter = 0
            batch_size = BatchSize(self.default_batch_size, self.min_batch_size, self.batch_size_growth_factor)
        
            async for chunk_str in response_generator:
                if "data" in chunk_str:
                    if self.raw_openai_output:
                        data = chunk_str
                    elif "[DONE]" in chunk_str:
                        continue
                    else:
                        data = json.loads(chunk_str.removeprefix("data: ").rstrip("\n\n")) if not self.raw_openai_output else chunk_str
                    batch.append(data)
                    batch_token_counter += 1
                    if batch_token_counter >= batch_size.current_batch_size:
                        if self.raw_openai_output:
                            batch = "".join(batch)
                        yield batch
                        batch = []
                        batch_token_counter = 0
                        batch_size.update()
            if batch:
                if self.raw_openai_output:
                    batch = "".join(batch)
                yield batch
            