# from peft import PeftModel
# from transformers import AutoModelForCausalLM

# model = AutoModelForCausalLM.from_pretrained("Qwen/Qwen2.5-0.5B-Instruct")
# model = PeftModel.from_pretrained(model, "shenghuanjiuer/fr-lora-mini")
# model.print_trainable_parameters()


from peft import PeftModel
from transformers import AutoModelForCausalLM

base = AutoModelForCausalLM.from_pretrained(
    "Qwen/Qwen2.5-0.5B-Instruct",
    torch_dtype="float16",
    trust_remote_code=True
)

model = PeftModel.from_pretrained(base, "shenghuanjiuer/fr-lora-mini")

found = False
for name, _ in model.named_parameters():
    if "lora_" in name:
        print("FOUND:", name)
        found = True

print("Has LoRA params:", found)

