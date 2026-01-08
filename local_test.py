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
        model="Qwen/Qwen2.5-0.5B-Instruct",
        messages=[{"role": "user", "content": "你好，请介绍一下你自己"}],
        temperature=0.7,
        max_tokens=100
    )
    print("响应:", response.choices[0].message.content)
except Exception as e:
    print(f"请求失败: {e}")


