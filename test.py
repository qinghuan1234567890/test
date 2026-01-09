import requests

url = "http://127.0.0.1:8000/v1/chat/completions"

payload = {
    "model": "shenghuanjiuer/fr-lora-mini",
    "messages": [
        {"role": "user", "content": "hi"}
    ],
    # "lora_name": "shenghuanjiuer/fr-lora-mini",
    "temperature": 0.7,
}

resp = requests.post(url, json=payload, timeout=300)
print(resp.json())


payload_1 = {
    "model": "shenghuanjiuer/fr-lora-mini-1",
    "messages": [
        {"role": "user", "content": "Please answer ONLY in French. Introduce Paris."}
    ],
    # "lora_name": "shenghuanjiuer/fr-lora-mini-1",
    "temperature": 0.7,
}

resp_1 = requests.post(url, json=payload_1, timeout=300)
print(resp_1.json())

url_1 = "http://127.0.0.1:8000/v1/models"

resp_2 = requests.get(url_1, timeout=60)
print(resp_2.json())