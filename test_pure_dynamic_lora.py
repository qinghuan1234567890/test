"""
纯动态 LoRA 加载测试脚本

支持两种模式:
1. 本地开发模式 (dev_server.py) - http://localhost:8000
2. RunPod Serverless 模式 - 云端 URL

使用方法:
    # 本地测试
    python test_pure_dynamic_lora.py --mode local

    # RunPod 测试
    python test_pure_dynamic_lora.py --mode runpod --endpoint https://your-endpoint.run
"""
import requests
import json
import time
import argparse

class LoRATester:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()

    def test_health(self):
        """健康检查"""
        print("\n" + "="*60)
        print("测试 1: 健康检查")
        print("="*60)

        try:
            # 尝试 /health 端点（仅本地模式支持）
            resp = self.session.get(f"{self.base_url}/health", timeout=5)

            if resp.status_code == 200:
                data = resp.json()
                print(f"\n✅ 服务健康!")
                print(f"   - 引擎已初始化: {data.get('engine_initialized')}")
                print(f"   - OpenAI 引擎已初始化: {data.get('openai_engine_initialized')}")
            else:
                print(f"\n⚠️  /health 端点不可用 (状态码: {resp.status_code})")
                print(f"   这可能是 RunPod Serverless 模式，尝试继续...")

        except requests.exceptions.ConnectionError:
            print(f"\n❌ 连接失败!")
            print(f"   请确认:")
            print(f"   1. 服务已启动 (本地: python dev_server.py)")
            print(f"   2. URL 正确: {self.base_url}")
            return False
        except Exception as e:
            print(f"\n⚠️  健康检查失败: {e}")
            print(f"   继续测试...")

        return True

    def test_single_lora(self):
        """测试单个 LoRA"""
        print("\n" + "="*60)
        print("测试 2: 单个 HuggingFace LoRA (法语)")
        print("="*60)

        url = f"{self.base_url}/v1/chat/completions"

        payload = {
            "model": "shenghuanjiuer/fr-lora-mini",
            "messages": [
                {"role": "user", "content": "Hi! Please answer ONLY in French. Introduce Paris."}
            ],
            "temperature": 0.7,
        }

        print(f"\n📤 URL: {url}")
        print(f"📦 LoRA: {payload['model']}")
        print(f"💬 提示: {payload['messages'][0]['content']}")

        start_time = time.time()

        try:
            resp = self.session.post(url, json=payload, timeout=300)
            elapsed = time.time() - start_time

            print(f"\n⏱️  响应时间: {elapsed:.2f}秒")

            if resp.status_code == 200:
                result = resp.json()

                # 处理可能的不同响应格式
                if "choices" in result:
                    content = result["choices"][0]["message"]["content"]
                elif "output" in result:
                    content = result["output"]
                else:
                    content = str(result)

                print(f"\n✅ 成功!")
                print(f"\n📄 响应:")
                print(f"   {content[:200]}...")

                # Token 使用统计
                if "usage" in result:
                    usage = result["usage"]
                    print(f"\n📊 Token 统计:")
                    print(f"   - 输入: {usage.get('prompt_tokens', 'N/A')}")
                    print(f"   - 输出: {usage.get('completion_tokens', 'N/A')}")
                    print(f"   - 总计: {usage.get('total_tokens', 'N/A')}")
            else:
                print(f"\n❌ 请求失败!")
                print(f"   状态码: {resp.status_code}")
                print(f"   错误: {resp.text[:300]}")

        except requests.exceptions.Timeout:
            print(f"\n⏰ 请求超时 (>300秒)")
        except Exception as e:
            print(f"\n❌ 错误: {e}")

    def test_multiple_loras(self):
        """测试多个 LoRA"""
        print("\n" + "="*60)
        print("测试 3: 多个 HuggingFace LoRA")
        print("="*60)

        test_cases = [
            {
                "name": "法语",
                "model": "shenghuanjiuer/fr-lora-mini",
                "prompt": "Please answer ONLY in French. Say hello."
            },
            {
                "name": "西班牙语",
                "model": "shenghuanjiuer/es-lora-mini-1",
                "prompt": "Please answer ONLY in Spanish. Say hello."
            }
        ]

        url = f"{self.base_url}/v1/chat/completions"

        for i, test_case in enumerate(test_cases, 1):
            print(f"\n📝 测试 {i}: {test_case['name']}")

            payload = {
                "model": test_case["model"],
                "messages": [{"role": "user", "content": test_case["prompt"]}],
                "temperature": 0.7,
            }

            start_time = time.time()

            try:
                resp = self.session.post(url, json=payload, timeout=300)
                elapsed = time.time() - start_time

                if resp.status_code == 200:
                    result = resp.json()
                    if "choices" in result:
                        content = result["choices"][0]["message"]["content"]
                    else:
                        content = str(result)

                    print(f"✅ 成功! ({elapsed:.2f}秒)")
                    print(f"   响应: {content[:80]}...")
                else:
                    print(f"❌ 失败! (状态码: {resp.status_code})")

            except Exception as e:
                print(f"❌ 错误: {e}")

    def test_list_models(self):
        """测试列出模型"""
        print("\n" + "="*60)
        print("测试 4: 查看可用模型")
        print("="*60)

        url = f"{self.base_url}/v1/models"

        try:
            resp = self.session.get(url, timeout=60)

            if resp.status_code == 200:
                result = resp.json()

                if "data" in result:
                    models = result["data"]
                    print(f"\n📋 共 {len(models)} 个可用模型:")
                    for model in models:
                        model_id = model.get("id", "unknown")
                        print(f"   - {model_id}")
                elif "object" in result and result["object"] == "list":
                    # RunPod 格式
                    print(f"\n📋 模型列表响应格式: {result}")
                else:
                    print(f"\n📋 响应: {result}")

                # 检查 LoRA
                lora_models = [m for m in models if "/" in m.get("id", "")] if "data" in result else []
                if lora_models:
                    print(f"\n🎯 检测到 {len(lora_models)} 个 LoRA:")
                    for lora in lora_models:
                        print(f"   - {lora.get('id')}")
                else:
                    print(f"\n💡 提示: 纯动态模式下，LoRA 在首次请求时加载")

            else:
                print(f"\n❌ 获取模型列表失败! (状态码: {resp.status_code})")

        except Exception as e:
            print(f"\n❌ 错误: {e}")

    def test_streaming(self):
        """测试流式响应"""
        print("\n" + "="*60)
        print("测试 5: 流式响应")
        print("="*60)

        url = f"{self.base_url}/v1/chat/completions"

        payload = {
            "model": "shenghuanjiuer/fr-lora-mini",
            "messages": [
                {"role": "user", "content": "Count from 1 to 5 in French."}
            ],
            "temperature": 0.7,
            "stream": True,
        }

        print(f"\n📤 发送流式请求...")

        try:
            resp = self.session.post(url, json=payload, timeout=300, stream=True)

            if resp.status_code == 200:
                print(f"\n📄 实时响应:\n")

                for line in resp.iter_lines():
                    if line:
                        line_str = line.decode('utf-8')
                        if line_str.startswith("data: ") and "[DONE]" not in line_str:
                            try:
                                data = json.loads(line_str[6:])
                                if "choices" in data and len(data["choices"]) > 0:
                                    delta = data["choices"][0].get("delta", {})
                                    content = delta.get("content", "")
                                    if content:
                                        print(content, end="", flush=True)
                                    elif "text" in delta:
                                        print(delta["text"], end="", flush=True)
                            except json.JSONDecodeError:
                                pass

                print("\n\n✅ 流式响应完成!")
            else:
                print(f"\n❌ 请求失败! (状态码: {resp.status_code})")

        except Exception as e:
            print(f"\n❌ 错误: {e}")

    def run_all_tests(self):
        """运行所有测试"""
        print("\n" + "="*60)
        print("🚀 纯动态 LoRA 加载测试")
        print("="*60)
        print(f"\n📍 测试目标: {self.base_url}")
        print("\n确保:")
        print("  - 服务已启动")
        print("  - ENABLE_LORA=true")
        print("  - MAX_LORAS=4")
        print("  - 网络连接正常（需要从 HuggingFace 下载 LoRA）")

        # 健康检查
        if not self.test_health():
            print("\n❌ 服务未就绪，终止测试")
            return

        # 运行所有测试
        self.test_single_lora()
        self.test_multiple_loras()
        self.test_list_models()
        self.test_streaming()

        print("\n" + "="*60)
        print("✅ 所有测试完成!")
        print("="*60)
        print("\n💡 提示:")
        print("  - 首次使用某个 LoRA 时会下载，可能较慢")
        print("  - 后续请求会使用缓存，速度更快")
        print("  - 查看 PURE_DYNAMIC_LORA.md 了解更多")


def main():
    parser = argparse.ArgumentParser(description="纯动态 LoRA 加载测试")
    parser.add_argument(
        "--mode",
        choices=["local", "runpod"],
        default="local",
        help="运行模式: local (本地开发服务器) 或 runpod (云端)"
    )
    parser.add_argument(
        "--endpoint",
        type=str,
        default="http://localhost:8000",
        help="服务端点 URL"
    )

    args = parser.parse_args()

    if args.mode == "local":
        base_url = args.endpoint
        print(f"\n🔧 本地开发模式")
        print(f"   URL: {base_url}")
        print(f"   启动方式: python dev_server.py")
    else:
        base_url = args.endpoint
        print(f"\n☁️  RunPod Serverless 模式")
        print(f"   URL: {base_url}")

    tester = LoRATester(base_url)
    tester.run_all_tests()


if __name__ == "__main__":
    main()
