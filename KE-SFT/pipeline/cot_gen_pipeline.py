import json
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils.db_schema import build_full_schema_info
from model.models import  call_llm, parse_to_json, call_llm_concurrent

import copy
from utils.prompt import *
from tqdm import  tqdm
os.environ["TOKENIZERS_PARALLELISM"] = "true"

LLM_MODEL_NAME = "gemini-1.5-pro"
LLM_API_KEY = "sk-kwA7LkH8Quj8qVQjB2Zitu0WpCA5U6dpJpzF3fTcynFW9QAp"
LLM_API_BASE = "https://yunwu.ai/v1/"

data_path = "/public/qth/text2sql_inference/output/bird_train/add_schema_list.json"
cot_path = "/public/qth/text2sql_inference/output/bird_train/add_cot_list.json"
with open(data_path, "r") as f:
    data = json.load(f)

cot_input = []
for qa in tqdm(data, total=len(data), desc="Processing QA"):
    db_name = qa["db_id"]
    question = qa['evidence'] + ";" + qa["question"]
    sql = qa['sql']
    schema_info = build_full_schema_info(qa['schema'],need_column_content=False, need_column_desc=False, shuffle=True)
    prompt_item = {
        "question": question,
        "schema": schema_info,
        "sql":sql
    }
    input_str = TRAIN_COT_GENERATION.format(**prompt_item)
    cot_input.append(input_str)

total_messages = []
for k, input_str in enumerate(cot_input):
    messages = [
        {"role": "user", "content": input_str},
    ]
    total_messages.append(messages)

responses = call_llm_concurrent(total_messages,LLM_MODEL_NAME, LLM_API_KEY, LLM_API_BASE )

for k, (qa, response) in enumerate(zip(data, responses)):
    print(response)
    # db_name = data['db_id']db_id
    response = response.replace("\n", " ")
    json_data = parse_to_json(response)
    qa['cot_list'] = json_data

with open(cot_path, 'w') as f:
    json.dump(data, f, ensure_ascii=False, indent=4)
