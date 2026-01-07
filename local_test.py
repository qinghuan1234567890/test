from openai import OpenAI

client = OpenAI(
    api_key="dummy-key",
    base_url="http://localhost:8000/v1",
)

print("=== 可用的模型列表 ===")
try:
    models = client.models.list()
    for model in models:
        print(f"- {model.id}")
except Exception as e:
    print(f"获取模型列表失败: {e}")

print("\n=== 测试聊天补全 ===")
try:
    response = client.chat.completions.create(
        model="lora1", 
        messages=[{"role": "user", "content": "你好，请介绍一下你自己"}],
        temperature=0.7,
        max_tokens=100,
    )
    print("响应:", response.choices[0].message.content)
except Exception as e:
    print(f"请求失败: {e}")

print("\n=== 测试流式聊天补全 ===")
try:
    response_stream = client.chat.completions.create(
        model="Qwen/Qwen2.5-0.5B-Instruct",
        messages=[{"role": "user", "content": "用一句话描述人工智能"}],
        temperature=0.7,
        max_tokens=50,
        stream=True,
    )
    print("流式响应:", end=" ", flush=True)
    for chunk in response_stream:
        if chunk.choices[0].delta.content:
            print(chunk.choices[0].delta.content, end="", flush=True)
    print()
except Exception as e:
    print(f"流式请求失败: {e}")
