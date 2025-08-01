import json
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from model.models import call_llm, parse_to_json, add_history, parse_to_sql,call_llm_concurrent
import argparse


LLM_MODEL_NAME = "gpt-4o-mini"
LLM_API_KEY = "sk-kwA7LkH8Quj8qVQjB2Zitu0WpCA5U6dpJpzF3fTcynFW9QAp"
LLM_API_BASE = "https://yunwu.ai/v1/"

def parse_arguments():
    parser = argparse.ArgumentParser(description="示例：命令行参数")
    parser.add_argument("--model_name", type=str, default="Qwen/Qwen2.5-Coder-32B-Instruct")
    parser.add_argument("--temperature", type=float, default=0.1)
    parser.add_argument("--input_file_path", type=str, default="output/Qwen2.5")
    parser.add_argument("output_folder", type=str, default="output/Qwen2.5")
    args = parser.parse_args()
    return args


def main():
    args = parse_arguments()
    test_data_path = args.input_file_path
    save_folder = args.output_folder
    temperature = args.temperature
    LLM_MODEL_NAME = args.model_name
    with open(test_data_path, "r") as f:
        testset = json.load(f)
    ### build single database schema info
    answer_list = []
    pred_dev = {} #
    total_messages = []
    for k, data in enumerate(testset):
        instruction = data['instruction']
        # print(instruction)
        messages = [
            {"role": "user", "content": instruction},
        ]
        total_messages.append(messages)
    responses = call_llm_concurrent(total_messages,LLM_MODEL_NAME, LLM_API_KEY, LLM_API_BASE )

    for k, (data, response) in enumerate(zip(testset,responses)):
        # print(response)
        db_name = data['db_name']
        json_data = parse_to_json(response)
        if "sql" in json_data:
            pred_sql = json_data["sql"]
        else:
            pred_sql = parse_to_sql(response)
        print("pred_sql: ", pred_sql)
        answer_list.append(pred_sql)
        pred_dev[str(k)] = pred_sql + "\t----- bird -----\t" + db_name
    # for k, data in enumerate(testset):
    #     instruction = data['instruction']
    #     db_name = data['db_name']
    #     try:
    #         # print(instruction)
    #         messages = [
    #             {"role": "user", "content": instruction},
    #         ]
    #         response = call_llm(messages, LLM_MODEL_NAME, LLM_API_KEY, LLM_API_BASE, max_tokens=5000,temperature=temperature)
    #         print(response)
    #         response = response.replace("\n", " ")
    #         json_data = parse_to_json(response)
    #         if "sql" in json_data:
    #             pred_sql = json_data["sql"]
    #         else:
    #             pred_sql = parse_to_sql(response)
    #         print("pred_sql: ", pred_sql)
    #     except Exception as e:
    #         print(str(e))
    #         pred_sql = " "
    #     answer_list.append(pred_sql)
    #     pred_dev[str(k)] = pred_sql + "\t----- bird -----\t" + db_name
    ### save answerlist
    save_res_folder = f"{save_folder}"
    if not os.path.exists(save_res_folder):
        os.makedirs(save_res_folder)
    save_pred_path = f"{save_res_folder}/predict_dev.json"
    with open(save_pred_path, 'w') as f:
        json.dump(pred_dev, f, indent=4)

if __name__ == '__main__':
    main()