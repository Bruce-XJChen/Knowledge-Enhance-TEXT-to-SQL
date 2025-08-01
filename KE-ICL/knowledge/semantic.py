import sys
import os
import yaml
import json
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from model.models import call_llm, parse_to_json, add_history
from knowledge.prompt import *
import concurrent.futures
from tqdm import tqdm

# 读取 YAML 文件
with open('./knowledge/config.yaml', 'r', encoding='utf-8') as file:
    config = yaml.safe_load(file)

# 访问配置值
model_name = config['DEFAULT_LLM_MODEL_NAME']
api_key = config['DEFAULT_LLM_API_KEY']
api_base = config['DEFAULT_LLM_API_BASE']




def process_item(data_item):
    """处理单个数据项的独立函数"""
    try:
        question = data_item['question']
        sql_query = data_item['sql']

        # 关键词提取
        keyword_extract_input = KEYWORD_EXTRACTION_PROMPT.format(question=question)
        keyword_extract_output = call_llm(keyword_extract_input, model_name, api_key, api_base)
        keywords = parse_to_json(keyword_extract_output)

        # 知识提取
        knowledge_item = {
            "question": question,
            "sql": sql_query,
            "keywords": keywords
        }
        knowledge_table = KNOWLEDGE_TABLE_PROMPT.format(**knowledge_item)
        knowledge_output = call_llm(knowledge_table, model_name, api_key, api_base)
        knowledge_list = parse_to_json(knowledge_output)

        return knowledge_list
    except Exception as e:
        print(f"Error processing item: {str(e)}")
        return []


def concurrent_processing(messages_list, max_workers=20):
    """并发处理所有数据项"""
    all_knowledge_list = []

    # 使用ThreadPoolExecutor实现并发
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        # 提交所有任务
        futures = [executor.submit(process_item, item) for item in messages_list]

        # 使用tqdm显示进度
        for future in tqdm(concurrent.futures.as_completed(futures), total=len(messages_list)):
            try:
                result = future.result()
                all_knowledge_list.extend(result)
            except Exception as e:
                print(f"Error in future result: {str(e)}")

    return all_knowledge_list
def deduplicate_dict_by_max_length(input_list, db_columns):
    # 用一个列表存储已经处理过的值
    values_dict = {}
    for keywords in input_list:
        # 获取每个字典的唯一键和值
        if len(keywords) != 1:
            continue
        for key, value in keywords.items():
            # check whether the value is in the database columns
            is_vaild_value = False
            for column in db_columns:
                if column in value:
                    is_vaild_value = True
            if is_vaild_value:
                if value not in values_dict:
                    values_dict[value] = key
                else:
                    values_dict[value] = key if len(key) > len(values_dict[value]) else values_dict[value]
                    #### Reverse the dictionary to get the result
    result_dict = {v: k for k, v in values_dict.items()}
    return result_dict

def extract_semantic_knowledge(message_list, db_name, schema_path, root_folder):
    all_schema_info = json.load(open(schema_path, "r"))
    db_schema = all_schema_info[db_name]['schema']
    db_folder = os.path.join(root_folder, db_name)
    if not os.path.exists(db_folder):
        os.mkdir(db_folder)
    db_kg_folder = os.path.join(db_folder, "kg")
    if not os.path.exists(db_kg_folder):
        os.mkdir(db_kg_folder)
    semantic_knowledge_save_path = os.path.join(db_kg_folder, "semantic_knowledge.json")
    if os.path.exists(semantic_knowledge_save_path):
        return
    all_knowledge_list = concurrent_processing(message_list)
    db_columns = []
    for table_info in db_schema['schema_items']:
        table_name = table_info['table_name']
        for column_info in table_info['column_names']:
            db_columns.append("{}.{}".format(table_name, column_info))
    output_dict = deduplicate_dict_by_max_length(all_knowledge_list, db_columns)

    with open(semantic_knowledge_save_path, "w") as semantic_knowledge_file:
        json.dump(output_dict, semantic_knowledge_file , ensure_ascii=False, indent=4)


if __name__ == '__main__':
    root_folder = "./data"
    schema_path = "/public/qth/data/OmniSQL-datasets/data/EHRSQL/schema.json"
    db_name = "eicu"
    db_folder = os.path.join(root_folder, db_name)
    if not os.path.exists(db_folder):
        os.mkdir(db_folder)
    db_kg_folder = os.path.join(db_folder, "kg")
    if not os.path.exists(db_kg_folder):
        os.mkdir(db_kg_folder)

    representative_data_path = os.path.join(db_kg_folder, "representive_sql.json")
    with open(representative_data_path, "r") as representative_data_file:
        representative_data = json.load(representative_data_file)
    semantic_knowledge_save_path = os.path.join(db_kg_folder, "semantic_knowledge.json")
    if not os.path.exists(semantic_knowledge_save_path):
        extract_semantic_knowledge(representative_data, db_name, schema_path, root_folder)



