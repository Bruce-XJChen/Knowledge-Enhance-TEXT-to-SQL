import json
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from tqdm import tqdm
from model.models import call_llm, parse_to_json, add_history
from knowledge.prompt import *
from utils.db_schema import  build_full_schema_info
### 读取config文件
import yaml

# 读取 YAML 文件
with open('./knowledge/config.yaml', 'r', encoding='utf-8') as file:
    config = yaml.safe_load(file)

# 访问配置值
model_name = config['DEFAULT_LLM_MODEL_NAME']
api_key = config['DEFAULT_LLM_API_KEY']
api_base = config['DEFAULT_LLM_API_BASE']

def explain_table_and_column(db_name, schema_path, root_folder):
    all_schema_info = json.load(open(schema_path, "r"))
    db_schema = all_schema_info[db_name]['schema']
    db_folder =  os.path.join(root_folder, db_name)
    if not os.path.exists(db_folder):
        os.mkdir(db_folder)
    db_kg_folder = os.path.join(db_folder, "kg")
    if not os.path.exists(db_kg_folder):
        os.mkdir(db_kg_folder)

    column_desc_knowledge = {}
    column_content_knowledge = {}
    column_desc_save_file = os.path.join(db_kg_folder, "column_desc.json")
    column_content_save_file = os.path.join(db_kg_folder, "column_content.json")
    if os.path.exists(column_content_save_file):
        return
    for table_info in tqdm(db_schema['schema_items'], total=len(db_schema['schema_items']), desc="Explain MetaTable Name"):
        #### for each table to build the prompt
        table_name = table_info['table_name']
        column_names = table_info['column_names']
        column_desc = table_info['column_comments']
        column_type = table_info['column_types']
        column_content = table_info['column_contents']
        #### check every table info to complete its description or Reconstruct its description
        for column_name, column_type, column_desc, column_content in zip(column_names, column_type, column_desc,
                                                                         column_content):
            db_schema_info = build_full_schema_info(db_schema, need_column_desc=False, need_foreign_key=False)
            ### clear null  to str null in column_content
            column_content = [str("NULL") if item is None else str(item) for item in column_content]
            # print(column_content)
            prompt1_item = {
                "schema": db_schema_info,
                "table_name": table_name,
                "column_name": column_name,
                "column_description": column_desc,
                "column_content": ",".join(column_content)
            }
            print(COLUMN_COMPLETION_PROMPT.format(**prompt1_item))
            response1 = call_llm(COLUMN_COMPLETION_PROMPT.format(**prompt1_item), model_name,api_key, api_base)
            print(response1)
            try:
                column_desc_add = parse_to_json(response1)
                ###
                need_complete = column_desc_add['need_complete']
                column_desc = column_desc_add['column_description']
                if need_complete:
                    column_desc_knowledge[f'{table_name}.{column_name}'] = column_desc

                print(need_complete, column_desc_add)
            except Exception as e:
                print(e)
            try:
                response2 = call_llm(COLUMN_CONTENT_EXPLANATION_PROMPT.format(**prompt1_item), model_name, api_key, api_base)
                column_content_explanation_dict = parse_to_json(response2)
                need_explanation = column_content_explanation_dict['need_explanation']
                column_content_explanation = column_content_explanation_dict['content_explanation']
                if need_explanation:
                    column_content_knowledge[f'{table_name}.{column_name}'] = column_content_explanation
            except Exception as e:
                print(e)
        ### save to local file

    with open(column_desc_save_file, 'w') as f:
        json.dump(column_desc_knowledge, f, ensure_ascii=False, indent=4)

    with open(column_content_save_file, 'w') as f:
        json.dump(column_content_knowledge, f, ensure_ascii=False, indent=4)


### Abbreviation


def get_db_content_abbrevation_various_expression(db_name, schema_path, root_folder):
    #### 仅仅判断Text 和 枚举的 INT 类型
    #### 当Text类时，仅仅保留 1 非字符编号 2 所有字符串长度不超过15
    #### 最后利用LLM 进行判断
    all_schema_info = json.load(open(schema_path, "r"))
    db_schema = all_schema_info[db_name]['schema']
    db_folder = os.path.join(root_folder, db_name)
    if not os.path.exists(db_folder):
        os.mkdir(db_folder)
    db_kg_folder = os.path.join(db_folder, "kg")
    if not os.path.exists(db_kg_folder):
        os.mkdir(db_kg_folder)
    column_abbreviation_dict = {}
    column_abbreviation_save_path = os.path.join(db_kg_folder, "column_abbreviation.json")
    if os.path.exists(column_abbreviation_save_path):
        return

    for table_info in tqdm(db_schema['schema_items'], total=len(db_schema['schema_items']), desc="Explain MetaTable Name"):
        #### for each table to build the prompt
        table_name = table_info['table_name']
        column_names = table_info['column_names']
        column_desc = table_info['column_comments']
        column_type = table_info['column_types']
        column_content = table_info['column_contents']
        #### check every table info to complete its description or Reconstruct its description
        for column_name, column_type, column_desc, column_content in zip(column_names, column_type, column_desc,
                                                                         column_content):
            ###
            if "text" in column_type.lower() and len(column_content) == 10:
                max_str_len = max([len(str(item)) for item in column_content])
                if max_str_len > 15:
                    continue
            if "varchar" in column_type.lower() and len(column_content) == 10:
                max_str_len = max([len(str(item)) for item in column_content])
                if max_str_len > 15:
                    continue
            if "int" in column_type.lower() and len(column_content) > 8:
                continue

            if "text" not in column_type.lower() and "varchar" not in column_type.lower() and "int" not in column_type.lower():
                continue
            column_name_token = []
            if "_" in column_name:
                column_name_token = column_name.lower().split("_")
            elif " " in column_name:
                column_name_token = column_name.lower().split(" ")
            elif column_name.lower() == "id":
                column_name_token = ['id']
            elif column_name.lower() == "code":
                column_name_token = ['code']
            if "id" in column_name_token or "code" in column_name_token:
                continue

            ####  check every table info to complete its description or Reconstruct its description
            db_schema_info = build_full_schema_info(db_schema, need_column_desc=False, need_foreign_key=False)
            ### clear null  to str null in column_content
            column_content = [str("NULL") if item is None else str(item) for item in column_content]
            # print(column_content)
            prompt1_item = {
                "schema": db_schema_info,
                "table_name": table_name,
                "column_name": column_name,
                "column_description": column_desc,
                "column_content": ",".join(column_content)
            }
            # print(COLUMN_COMPLETION_PROMPT.format(**prompt1_item))
            response1 = call_llm(COLUMN_EXPRESSION_VARIATION_PROMPT.format(**prompt1_item),model_name,api_key,api_base )
            # print(response1)
            try:
                is_variation_dict = parse_to_json(response1)
                is_variation = is_variation_dict['has_variations']
                variation_type = is_variation_dict['variation_types']
            except Exception as e:
                is_variation = False
                print("error", e)
            if is_variation:
                try:
                    response2 = call_llm(SYNONYM_EXTRACTION_PROMPT.format(**prompt1_item), model_name,api_key,api_base)
                    column_content_synonym_dict = parse_to_json(response2)
                    column_abbreviation_dict[f'{table_name}.{column_name}'] = column_content_synonym_dict
                except Exception as e:
                    print("error", e)
    ### save to local file
    with open(column_abbreviation_save_path, 'w') as f:
        json.dump(column_abbreviation_dict, f, ensure_ascii=False, indent=4)



if __name__ == "__main__":
    root_folder = "./data"
    schema_path = "/public/qth/data/OmniSQL-datasets/data/EHRSQL/schema.json"
    db_name = "eicu"
    explain_table_and_column(db_name, schema_path, root_folder)
    get_db_content_abbrevation_various_expression(db_name, schema_path, root_folder)