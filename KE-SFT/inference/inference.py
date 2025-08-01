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
    parser.add_argument("--lora_path", type=str, default="output/Qwen2.5-Coder-32B-Instruct/checkpoint-1000")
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
    model = PeftModel.from_pretrained(model, adapter_name_or_path, device_map="auto", trust_remote_code=True)
    tokenizer = AutoTokenizer.from_pretrained(model_name)

    model.eval()

    ###load
    with open(input_file_path, "r") as f:
        testset = json.load(f)
    answer_list = []
    pred_dev = {} #
    for k, data in enumerate(tqdm(testset, desc="Running inference", unit="sample", total=len(testset))):
        instruction = data['instruction']
        db_name = data['db_name']
        try:
            messages = [
                {"role": "user", "content": instruction},
            ]
            ###model
            text = tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True
            )
            model_inputs = tokenizer([text], return_tensors="pt").to(model.device)

            generated_ids = model.generate(
                **model_inputs,
                max_new_tokens=max_length,
                temperature=temperature,
                top_p=top_p,
            )
            generated_ids = [
                output_ids[len(input_ids):] for input_ids, output_ids in zip(model_inputs.input_ids, generated_ids)
            ]

            response = tokenizer.batch_decode(generated_ids, skip_special_tokens=True)[0]

            print(response)
            response = response.replace("\n", " ")
            json_data = parse_to_json(response)
            if "sql" in json_data:
                pred_sql = json_data["sql"]
            else:
                pred_sql = parse_to_sql(response)
            print("pred_sql: ", pred_sql)
        except Exception as e:
            print(str(e))
            pred_sql = " "
        answer_list.append(pred_sql)
        pred_dev[str(k)] = pred_sql + "\t----- bird -----\t" + db_name
    ### save answerlist
    save_res_folder = f"{output_folder}"
    if not os.path.exists(save_res_folder):
        os.makedirs(save_res_folder)
    save_pred_path = f"{save_res_folder}/predict_dev.json"
    with open(save_pred_path, 'w') as f:
        json.dump(pred_dev, f, indent=4)


if __name__ == '__main__':
    main()




