import json
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from model.models import call_llm, parse_to_json, add_history,call_llm_concurrent
import random
from augment.prompt import *
from utils.db_schema import  select_sql_relevant_schema, build_full_schema_info
os.environ["TOKENIZERS_PARALLELISM"] = "true"
from utils.input_normalize import normalize_qa_pair
### 读取config文件
import yaml

# 读取 YAML 文件
with open('./knowledge/config.yaml', 'r', encoding='utf-8') as file:
    config = yaml.safe_load(file)

# 访问配置值
model_name = config['DEFAULT_LLM_MODEL_NAME']
api_key = config['DEFAULT_LLM_API_KEY']
api_base = config['DEFAULT_LLM_API_BASE']




def augument_sqls_on_selected_column(db_name, qa_list, schema_path, root_folder):

    all_schema_info = json.load(open(schema_path, "r"))
    db_schema = all_schema_info[db_name]['schema']
    db_folder = os.path.join(root_folder, db_name)
    if not os.path.exists(db_folder):
        os.mkdir(db_folder)
    db_aug_folder = os.path.join(db_folder, "aug")
    if not os.path.exists(db_aug_folder):
        os.mkdir(db_aug_folder)

    aug_queries = []
    ####sql
    for qa in qa_list:
        question = qa['question']
        sql = qa['sql']
        relevant_schema = select_sql_relevant_schema(db_schema,sql)
        new_schema_info = build_full_schema_info(relevant_schema, need_column_content=True)
        input_item = {
            'question': question,
            'sql': sql,
            'schema': new_schema_info
        }
        aug_query = COLUMN_NAME_DESTURB_PROMPT.format(**input_item)
        aug_queries.append(aug_query)
    ###call LLM
    aug_qa_pairs = []
    reponses = call_llm_concurrent(aug_queries, model_name,api_key, api_base)
    for response in reponses:
        try:
            print(response)
            json_data = parse_to_json(response)
            json_data['db_name'] = db_name
            print(json_data)
            aug_qa_pairs.append(json_data)
        except Exception as e:
            print(e)
            continue
    # aug_on_colum_name_path = os.path.join(db_aug_folder, f"{data_type}_aug_on_colum_name.json")
    # with open(aug_on_colum_name_path, 'a') as f:
    #     json.dump(aug_qa_pairs, f, indent=4)

    return aug_qa_pairs


def augument_sqls_on_condition_value(db_name, qa_list, schema_path, root_folder):
    all_schema_info = json.load(open(schema_path, "r"))
    db_schema = all_schema_info[db_name]['schema']
    db_folder = os.path.join(root_folder, db_name)
    if not os.path.exists(db_folder):
        os.mkdir(db_folder)
    db_aug_folder = os.path.join(db_folder, "aug")
    if not os.path.exists(db_aug_folder):
        os.mkdir(db_aug_folder)

    aug_queries = []
    ####sql
    for qa in qa_list:
        question = qa['question']
        sql = qa['sql']
        relevant_schema = select_sql_relevant_schema(db_schema,sql)
        new_schema_info = build_full_schema_info(relevant_schema, need_column_content=True)
        input_item = {
            'question': question,
            'sql': sql,
            'schema': new_schema_info
        }
        aug_query = FILTER_VALUE_DESTURB_PROMPT.format(**input_item)
        aug_queries.append(aug_query)
    ###call LLM
    aug_qa_pairs = []
    reponses = call_llm_concurrent(aug_queries, model_name,api_key, api_base)
    for response in reponses:
        try:
            json_data = parse_to_json(response)
            json_data['db_name'] = db_name
            aug_qa_pairs.append(json_data)
        except Exception as e:
            print(e)
            continue
    # aug_on_filter_value_path = os.path.join(db_aug_folder, f"{data_type}_on_filter_value.json")
    # with open(aug_on_filter_value_path, 'a') as f:
    #     json.dump(aug_qa_pairs, f, indent=4)
    return aug_qa_pairs

def augment_qa_pairs_on_question_style(db_name, qa_list, schema_path, root_folder,style_num=2):

    all_schema_info = json.load(open(schema_path, "r"))
    db_schema = all_schema_info[db_name]['schema']
    db_folder = os.path.join(root_folder, db_name)
    if not os.path.exists(db_folder):
        os.mkdir(db_folder)
    db_aug_folder = os.path.join(db_folder, "aug")
    if not os.path.exists(db_aug_folder):
        os.mkdir(db_aug_folder)

    question_style_transform_list = []
    for qa in qa_list:
        try:
            question = qa['question']
            sql = qa['sql']
            relevant_schema = select_sql_relevant_schema(db_schema, sql)
            new_schema_info = build_full_schema_info(relevant_schema, need_column_content=True)
            selected_style = random.sample(list(style2desc.keys()), style_num)
            for style in selected_style:
                style_info = style2desc[style]
                # print(style_info)
                input_item = {
                    "schema": new_schema_info,
                    "question": question,
                    "sql": sql,
                    "style": style_info
                }
                style_prompt = QUESTION_STYLE_TRANSFORM_PROMPT.format(**input_item)
                question_style_transform_list.append(style_prompt)
        except:
            print(qa)
            continue
    ###call LLM
    aug_qa_pairs = []
    reponses = call_llm_concurrent(question_style_transform_list, model_name,api_key, api_base)
    for response in reponses:
        try:
            json_data = parse_to_json(response)
            json_data['db_name'] = db_name
            aug_qa_pairs.append(json_data)
        except Exception as e:
            print(e)
            continue
    # aug_on_filter_value_path = os.path.join(db_aug_folder, f"{data_type}_aug_on_question_style.json")
    # with open(aug_on_filter_value_path, 'a') as f:
    #     json.dump(aug_qa_pairs, f, indent=4)
    return aug_qa_pairs


if __name__ == '__main__':
    root_folder = "./data/EHRSQL"
    schema_path = "/public/qth/data/OmniSQL-datasets/data/EHRSQL/schema.json"
    db_name = "eicu"
    db_folder = os.path.join(root_folder, db_name)
    if not os.path.exists(db_folder):
        os.mkdir(db_folder)
    db_syn_folder = os.path.join(db_folder, "syn")
    ####
    high_quality_qa_pair = os.path.join(db_syn_folder, "high_scored_qa_list.json")
    with open(high_quality_qa_pair, 'r') as f:
        high_qa_pairs = json.load(f)
    origin_qa_pair = []
    for qa in high_qa_pairs:
        qa_item = {
            'question': qa['question'],
            'sql': qa['sql'],
            'db_name': db_name
        }
        origin_qa_pair.append(qa_item)
    ###EXP selected 15
    exp_qa_pair = random.sample(origin_qa_pair, 15)
    ###aug on column name
    aug_on_column_qas = augument_sqls_on_selected_column(db_name, exp_qa_pair, schema_path, root_folder)
    aug_on_filter_value_qas = augument_sqls_on_condition_value(db_name, exp_qa_pair, schema_path, root_folder)
    ###aug on question style
    total_qa_pair = exp_qa_pair + aug_on_column_qas + aug_on_filter_value_qas
    total_qa_pair = normalize_qa_pair(total_qa_pair)
    aug_on_question_qas =  augment_qa_pairs_on_question_style(db_name, exp_qa_pair, schema_path, root_folder)
    final_qa_pair = total_qa_pair + aug_on_question_qas
    print("Length of aug on column qa: ", len(aug_on_column_qas))
    print("Length of aug on filter value qa: ", len(aug_on_filter_value_qas))
    print("Length of aug on question style qa: ", len(aug_on_question_qas))
    print("Length of final_qa_pair: ", len(final_qa_pair))
