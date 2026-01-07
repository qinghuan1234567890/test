"""
多 LoRA 适配器测试脚本
用于测试动态 LoRA 切换功能
"""
import os
import json
from openai import OpenAI


def test_multi_lora():
    """测试多 LoRA 功能"""

    # 配置
    api_key = os.environ.get("RUNPOD_API_KEY")
    endpoint_id = os.environ.get("RUNPOD_ENDPOINT_ID", "your-endpoint-id")

    if not api_key:
        print("❌ 错误: 请设置环境变量 RUNPOD_API_KEY")
        return

    base_url = f"https://api.runpod.ai/v2/{endpoint_id}/openai/v1"

    print("=" * 60)
    print("🧪 多 LoRA 适配器测试")
    print("=" * 60)
    print(f"Endpoint: {endpoint_id}")
    print()

    # 初始化客户端
    client = OpenAI(api_key=api_key, base_url=base_url)

    # 测试 1: 列出所有可用模型
    print("=" * 60)
    print("测试 1: 获取可用模型列表")
    print("=" * 60)
    try:
        models = client.models.list()
        print("✅ 成功获取模型列表:")
        for model in models:
            print(f"  - {model.id}")
        print()
    except Exception as e:
        print(f"❌ 失败: {e}\n")
        return

    # 测试 2: 使用基础模型 (无 LoRA)
    print("=" * 60)
    print("测试 2: 使用基础模型 (无 LoRA)")
    print("=" * 60)
    try:
        response = client.chat.completions.create(
            model="qwen2.5-7b",
            messages=[{"role": "user", "content": "简单介绍一下你自己"}],
            max_tokens=100,
            temperature=0.7
        )
        print("✅ 成功!")
        print(f"回复: {response.choices[0].message.content}\n")
    except Exception as e:
        print(f"❌ 失败: {e}\n")

    # 测试 3: 使用不同的 LoRA
    test_loras = [
        {
            "name": "lora-chinese",
            "prompt": "解释一下什么是机器学习",
            "description": "中文问答 LoRA"
        },
        {
            "name": "lora-code",
            "prompt": "写一个Python快速排序函数",
            "description": "代码生成 LoRA"
        },
        {
            "name": "lora-medical",
            "prompt": "什么是高血压?",
            "description": "医疗问答 LoRA"
        }
    ]

    for lora in test_loras:
        print("=" * 60)
        print(f"测试: 使用 {lora['description']}")
        print("=" * 60)

        try:
            response = client.chat.completions.create(
                model=lora["name"],
                messages=[{"role": "user", "content": lora["prompt"]}],
                max_tokens=200,
                temperature=0.7
            )
            print(f"✅ 成功使用 LoRA: {lora['name']}")
            print(f"回复: {response.choices[0].message.content}\n")
        except Exception as e:
            print(f"❌ LoRA '{lora['name']}' 测试失败: {e}\n")

    # 测试 4: 流式输出测试
    print("=" * 60)
    print("测试 4: 流式输出 (使用 lora-code)")
    print("=" * 60)
    try:
        response = client.chat.completions.create(
            model="lora-code",
            messages=[{"role": "user", "content": "用JavaScript写一个斐波那契数列"}],
            max_tokens=150,
            temperature=0.5,
            stream=True
        )
        print("✅ 流式输出:")
        print("-" * 60)
        for chunk in response:
            if chunk.choices[0].delta.content:
                print(chunk.choices[0].delta.content, end="", flush=True)
        print("\n" + "-" * 60 + "\n")
    except Exception as e:
        print(f"❌ 流式测试失败: {e}\n")

    # 测试 5: 错误处理 (不存在的 LoRA)
    print("=" * 60)
    print("测试 5: 错误处理 (请求不存在的 LoRA)")
    print("=" * 60)
    try:
        response = client.chat.completions.create(
            model="non-existent-lora",
            messages=[{"role": "user", "content": "测试"}],
            max_tokens=50
        )
        print("⚠️  应该返回错误但没有\n")
    except Exception as e:
        print(f"✅ 正确捕获错误: {e}\n")

    # 测试总结
    print("=" * 60)
    print("✨ 所有测试完成!")
    print("=" * 60)
    print("\n💡 提示:")
    print("  - 查看上面的测试结果")
    print("  - 如果某些 LoRA 测试失败,检查 LORA_MODULES 配置")
    print("  - 使用 /v1/models 端点查看所有可用的 LoRA")
    print()


def test_runpod_format():
    """测试 RunPod 原生格式 (带 lora_name 参数)"""
    import requests

    api_key = os.environ.get("RUNPOD_API_KEY")
    endpoint_id = os.environ.get("RUNPOD_ENDPOINT_ID", "your-endpoint-id")

    if not api_key:
        print("❌ 错误: 请设置环境变量 RUNPOD_API_KEY")
        return

    url = f"https://api.runpod.ai/v2/{endpoint_id}/runsync"

    print("=" * 60)
    print("测试 RunPod 原生格式 (带 lora_name)")
    print("=" * 60)

    # 测试请求
    test_requests = [
        {
            "lora_name": "lora-chinese",
            "prompt": "什么是深度学习?"
        },
        {
            "lora_name": "lora-code",
            "prompt": "写一个冒泡排序"
        }
    ]

    for test in test_requests:
        print(f"\n🎯 使用 LoRA: {test['lora_name']}")
        print(f"提示词: {test['prompt']}")

        payload = {
            "input": {
                "lora_name": test["lora_name"],
                "messages": [{"role": "user", "content": test["prompt"]}],
                "sampling_params": {
                    "temperature": 0.7,
                    "max_tokens": 150
                }
            }
        }

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }

        try:
            response = requests.post(url, json=payload, headers=headers)
            response.raise_for_status()
            result = response.json()

            if "output" in result:
                print("✅ 成功!")
                print(f"回复: {result['output']}\n")
            else:
                print(f"❌ 失败: {result}\n")
        except Exception as e:
            print(f"❌ 请求失败: {e}\n")


if __name__ == "__main__":
    import sys

    # 检查环境变量
    if not os.environ.get("RUNPOD_API_KEY"):
        print("❌ 错误: 请设置环境变量 RUNPOD_API_KEY")
        print("   示例: export RUNPOD_API_KEY='your_api_key'")
        sys.exit(1)

    if not os.environ.get("RUNPOD_ENDPOINT_ID") or os.environ.get("RUNPOD_ENDPOINT_ID") == "your-endpoint-id":
        print("⚠️  警告: 请设置环境变量 RUNPOD_ENDPOINT_ID")
        print("   示例: export RUNPOD_ENDPOINT_ID='abc123-xyz456'")
        print()

    # 运行测试
    test_mode = os.environ.get("TEST_MODE", "openai")

    if test_mode == "runpod":
        test_runpod_format()
    else:
        test_multi_lora()

    print("🎉 测试脚本执行完成!")
