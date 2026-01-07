from openai import OpenAI

client = OpenAI(
    api_key="rpa_USP29YWXX4TJZIN928WQMH4M83WCXOAPGO4NE3XLabnqpk",
    base_url="https://api.runpod.ai/v2/nfuh8a2jed3nz5/openai/v1",
)

# # 使用基础模型
# response = client.chat.completions.create(
#     model="Qwen/Qwen2.5-7b-instruct",
#     messages=[{"role": "user", "content": "Hello!"}]
# )
models = client.models.list()
print("=== 可用的模型列表 ===")
for model in models:
    print(f"- {model.id}")

# 使用 LoRA 适配器
response = client.chat.completions.create(
    model="my-lora-adapter",  # 使用配置的 LoRA 名称
    messages=[{"role": "user", "content": "hi"}],
    timeout=300.0  # 设置超时时间为 300 秒（5 分钟）
)
print("response:", response)