"""
配置验证脚本
在部署前验证 LORA_MODULES 等配置是否正确
"""
import os
import sys
import json


def validate_lora_modules_config(config_str):
    """验证 LORA_MODULES 配置"""
    print("=" * 60)
    print("LORA_MODULES 配置验证")
    print("=" * 60)

    # 检查是否为空
    if not config_str or config_str.strip() == "":
        print("⚠️  LORA_MODULES 未设置 (将不使用 LoRA)")
        return True, "未配置 LoRA"

    # 尝试解析 JSON
    try:
        lora_list = json.loads(config_str)
        print(f"✅ JSON 解析成功")
    except json.JSONDecodeError as e:
        print(f"❌ JSON 格式错误: {e}")
        return False, f"JSON 解析失败: {e}"

    # 检查是否为数组
    if not isinstance(lora_list, list):
        print(f"❌ 配置必须是数组格式")
        return False, "配置必须是数组"

    # 检查数组是否为空
    if len(lora_list) == 0:
        print(f"⚠️  LoRA 列表为空")
        return True, "LoRA 列表为空"

    # 验证每个 LoRA 配置
    print(f"\n验证 {len(lora_list)} 个 LoRA 配置:")

    all_valid = True
    errors = []

    for i, lora in enumerate(lora_list, 1):
        print(f"\nLoRA #{i}:")

        # 检查必需字段
        if 'name' not in lora:
            print(f"  ❌ 缺少 'name' 字段")
            all_valid = False
            errors.append(f"LoRA #{i}: 缺少 name")
            continue

        if 'path' not in lora:
            print(f"  ❌ 缺少 'path' 字段")
            all_valid = False
            errors.append(f"LoRA #{i}: 缺少 path")
            continue

        name = lora['name']
        path = lora['path']

        # 检查 name 格式
        if not name or not isinstance(name, str):
            print(f"  ❌ name 必须是非空字符串")
            all_valid = False
            errors.append(f"LoRA #{i}: name 无效")
            continue

        # 检查 path 格式
        if not path or not isinstance(path, str):
            print(f"  ❌ path 必须是非空字符串")
            all_valid = False
            errors.append(f"LoRA #{i}: path 无效")
            continue

        # 检查 name 是否重复
        names = [l.get('name') for l in lora_list if 'name' in l]
        if names.count(name) > 1:
            print(f"  ❌ name '{name}' 重复")
            all_valid = False
            errors.append(f"LoRA #{i}: name 重复")
            continue

        # 检查可选字段
        optional_fields = ['base_model_name']
        for field in optional_fields:
            if field in lora:
                print(f"  ✓ {field}: {lora[field]}")

        print(f"  ✅ name: {name}")
        print(f"  ✅ path: {path}")

    if all_valid:
        print(f"\n✅ 所有 LoRA 配置有效!")
        print(f"   总计: {len(lora_list)} 个 LoRA")
        return True, "配置有效"
    else:
        print(f"\n❌ 发现 {len(errors)} 个错误:")
        for error in errors:
            print(f"  - {error}")
        return False, "配置无效"


def validate_env_variables():
    """验证环境变量配置"""
    print("\n" + "=" * 60)
    print("环境变量验证")
    print("=" * 60)

    # 必需的环境变量
    required_vars = {
        'MODEL_NAME': '基础模型名称',
    }

    # LoRA 相关的环境变量
    lora_vars = {
        'ENABLE_LORA': '是否启用 LoRA',
        'MAX_LORAS': '最大 LoRA 数量',
        'MAX_LORA_RANK': 'LoRA 最大 rank',
        'LORA_MODULES': 'LoRA 配置 (JSON)',
    }

    # 可选的环境变量
    optional_vars = {
        'GPU_MEMORY_UTILIZATION': 'GPU 内存利用率',
        'MAX_NUM_SEQS': '最大批处理数量',
        'MAX_CPU_LORAS': 'CPU 缓存的 LoRA 数量',
    }

    print("\n必需变量:")
    all_present = True
    for var, desc in required_vars.items():
        value = os.environ.get(var)
        if value:
            print(f"  ✅ {var}: {value}")
        else:
            print(f"  ❌ {var} ({desc}) - 未设置")
            all_present = False

    print("\nLoRA 相关变量:")
    for var, desc in lora_vars.items():
        value = os.environ.get(var)
        if value:
            print(f"  ✅ {var}: {value[:100]}..." if len(value) > 100 else f"  ✅ {var}: {value}")
        else:
            print(f"  ⚪ {var} ({desc}) - 未设置 (使用默认值)")

    print("\n可选变量:")
    for var, desc in optional_vars.items():
        value = os.environ.get(var)
        if value:
            print(f"  ✅ {var}: {value}")
        else:
            print(f"  ⚪ {var} ({desc}) - 未设置")

    return all_present


def generate_example_config():
    """生成示例配置"""
    print("\n" + "=" * 60)
    print("示例配置生成")
    print("=" * 60)

    examples = {
        "简单配置": [
            {"name": "lora-chinese", "path": "/runpod-volume/loras/chinese"}
        ],
        "多 LoRA 配置": [
            {"name": "lora-chinese", "path": "/runpod-volume/loras/chinese"},
            {"name": "lora-code", "path": "/runpod-volume/loras/code"},
            {"name": "lora-medical", "path": "/runpod-volume/loras/medical"}
        ],
        "HuggingFace Hub": [
            {"name": "my-lora", "path": "username/lora-adapter"}
        ],
        "带 base_model": [
            {"name": "my-lora", "path": "/path/to/lora", "base_model_name": "gpt2"}
        ]
    }

    print("\n示例配置 (可直接复制使用):")
    for name, config in examples.items():
        print(f"\n# {name}")
        print(json.dumps(config, indent=2))
        print()


def interactive_config_builder():
    """交互式配置构建器"""
    print("\n" + "=" * 60)
    print("交互式 LoRA 配置构建器")
    print("=" * 60)

    loras = []

    while True:
        print(f"\n当前配置了 {len(loras)} 个 LoRA")

        choice = input("\n选择操作:\n  1. 添加 LoRA\n  2. 完成配置\n  3. 取消\n> ")

        if choice == "1":
            name = input("  LoRA 名称 (如: lora-chinese): ").strip()
            if not name:
                print("  ❌ 名称不能为空")
                continue

            path = input("  LoRA 路径 (如: /runpod-volume/loras/chinese): ").strip()
            if not path:
                print("  ❌ 路径不能为空")
                continue

            base_model = input("  基础模型 (可选,直接回车跳过): ").strip()

            lora_config = {"name": name, "path": path}
            if base_model:
                lora_config["base_model_name"] = base_model

            loras.append(lora_config)
            print(f"  ✅ 已添加: {name}")

        elif choice == "2":
            if loras:
                print("\n生成的配置:")
                config_json = json.dumps(loras, indent=2)
                print(config_json)

                print("\n环境变量格式 (一行):")
                print(f"LORA_MODULES='{config_json.replace(chr(10), '')}'")

                print("\nPowerShell 格式:")
                ps_format = json.dumps(loras, separators=(',', ':'))
                print(f'$env:LORA_MODULES="{ps_format}"')

                return loras
            else:
                print("  ❌ 未配置任何 LoRA")
                return []

        elif choice == "3":
            return []

        else:
            print("  ❌ 无效选择")


def main():
    """主函数"""
    print("\n" + "🔧" * 30)
    print("配置验证工具")
    print("🔧" * 30 + "\n")

    # 检查命令行参数
    if len(sys.argv) > 1:
        if sys.argv[1] == "--example":
            generate_example_config()
            return 0
        elif sys.argv[1] == "--interactive":
            loras = interactive_config_builder()
            return 0
        elif sys.argv[1] == "--validate":
            # 验证配置
            config = os.environ.get("LORA_MODULES", "")
            is_valid, msg = validate_lora_modules_config(config)
            validate_env_variables()
            return 0 if is_valid else 1

    # 默认: 运行所有验证
    print("模式选择:")
    print("  1. 验证当前配置")
    print("  2. 生成示例配置")
    print("  3. 交互式构建配置")
    print("  4. 运行所有验证")

    choice = input("\n请选择 (1-4): ").strip()

    if choice == "1":
        config = os.environ.get("LORA_MODULES", "")
        is_valid, msg = validate_lora_modules_config(config)
        validate_env_variables()
        return 0 if is_valid else 1

    elif choice == "2":
        generate_example_config()
        return 0

    elif choice == "3":
        interactive_config_builder()
        return 0

    elif choice == "4":
        # 运行所有验证
        config = os.environ.get("LORA_MODULES", "")
        is_valid, msg = validate_lora_modules_config(config)
        validate_env_variables()
        generate_example_config()

        if is_valid:
            print("\n" + "=" * 60)
            print("✅ 配置验证完成!")
            print("=" * 60)
            return 0
        else:
            print("\n" + "=" * 60)
            print("❌ 配置验证失败,请修复错误")
            print("=" * 60)
            return 1

    else:
        print("无效选择")
        return 1


if __name__ == "__main__":
    exit(main())
