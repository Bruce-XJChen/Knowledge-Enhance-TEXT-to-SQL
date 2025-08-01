import json
import os
import sys
from tqdm import tqdm
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

os.environ["TOKENIZERS_PARALLELISM"] = "true"

from peft import PeftModel
import os
from transformers import AutoModelForCausalLM, AutoTokenizer
import json
from model.models import parse_to_json, parse_to_sql
import argparse

def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model_name", type=str, default="Qwen/Qwen2.5-Coder-32B-Instruct")
    parser.add_argument("--lora_path", type=str, default="")
    parser.add_argument("--max_length", type=int, default=4096)
    parser.add_argument("--temperature", type=float, default=0.1)
    parser.add_argument("--top_p", type=float, default=0.9)
    parser.add_argument("--input_file_path", type=str, default="output/Qwen2.5")
    parser.add_argument("output_folder", type=str, default="output/Qwen2.5")
    args = parser.parse_args()
    return args


def main():
    args = parse_args()
    model_name = args.model_name
    adapter_name_or_path = args.lora_path
    max_length = args.max_length
    temperature = args.temperature
    top_p = args.top_p
    input_file_path = args.input_file_path
    output_folder = args.output_folder

    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        torch_dtype="auto",
        device_map="auto"
    )

    # 判断是否指定了 LoRA 路径
    if adapter_name_or_path != "":
        model = PeftModel.from_pretrained(
            model,
            adapter_name_or_path,
            device_map="auto",
            trust_remote_code=True
        )

    tokenizer = AutoTokenizer.from_pretrained(model_name)

    model.eval()

    num_return_sequences = 7  # 生成 3 个备选 SQL
    max_length = 4096
    temperature = 0.8
    top_p = 0.9

    with open(input_file_path, "r") as f:
        testset = json.load(f)

    all_results = []  # 最终保存的结果列表

    for k, data in enumerate(tqdm(testset, desc="Running sampling", unit="sample", total=len(testset))):
        instruction = data['instruction']
        db_name = data['db_name']
        try:
            messages = [{"role": "user", "content": instruction}]

            # 构造输入
            text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            model_inputs = tokenizer([text], return_tensors="pt").to(model.device)

            # ===== 采样生成多个结果 =====
            generated_ids = model.generate(
                **model_inputs,
                max_new_tokens=max_length,
                do_sample=True,
                temperature=temperature,
                top_p=top_p,
                num_return_sequences=num_return_sequences,
            )

            input_len = model_inputs.input_ids.shape[1]
            generated_ids = generated_ids[:, input_len:]  # 去除输入部分

            responses = tokenizer.batch_decode(generated_ids, skip_special_tokens=True)
            # print(responses)
            sql_list = []
            for response in responses:
                response = response.replace("\n", " ")
                try:
                    json_data = parse_to_json(response)
                    if "sql" in json_data:
                        pred_sql = json_data["sql"]
                    else:
                        pred_sql = parse_to_sql(response)
                except Exception as e:
                    print(f"Parsing error: {e}")
                    pred_sql = " "
                sql_list.append(pred_sql)

            # 保存本条样本的所有生成 SQL
            all_results.append({
                "id": k,
                "db_name": db_name,
                "sqls": sql_list
            })

        except Exception as e:
            print(f"Error on item {k}: {e}")
            all_results.append({
                "id": k,
                "db_name": db_name,
                "sqls": [" " for _ in range(num_return_sequences)]
            })

    # 可选：将结果写入文件
    ### save answerlist
    save_res_folder = f"{output_folder}"
    if not os.path.exists(save_res_folder):
        os.makedirs(save_res_folder)
    save_pred_path = f"{save_res_folder}/sampled_sqls.json"
    with open(save_pred_path, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)


if __name__ == '__main__':
    main()




