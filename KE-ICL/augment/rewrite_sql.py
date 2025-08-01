import json
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from model.models import call_llm, parse_to_json, add_history,call_llm_concurrent
import random
from augment.prompt import *
from utils.db_schema import  select_sql_relevant_schema, build_full_schema_info
os.environ["TOKENIZERS_PARALLELISM"] = "true"

### 读取config文件
import yaml

# 读取 YAML 文件
with open('./knowledge/config.yaml', 'r', encoding='utf-8') as file:
    config = yaml.safe_load(file)

# 访问配置值
model_name = config['DEFAULT_LLM_MODEL_NAME']
api_key = config['DEFAULT_LLM_API_KEY']
api_base = config['DEFAULT_LLM_API_BASE']


#### Question-Style Transformation
def get_sql_column_info(sql, schema, enum_column_dict):
    sql = sql.lower()
    sql_column_info = {}
    for table_info in schema['schema_items']:
        table_name = table_info['table_name'].lower()
        if table_name in sql:
            #### finding column info
            sql_column_info[table_name] = {"table_desc":table_info['table_comment'], "column_info": []}
            column_names = table_info['column_names']
            column_types = table_info['column_types']
            column_descs = table_info['column_comments']
            for column_name, column_type, column_desc in zip(column_names, column_types, column_descs):
                if column_name.lower() in sql:
                    column_key = "{}.{}".format(table_name.lower(), column_name.lower())
                    if column_key in enum_column_dict:
                        possible_synonyms = enum_column_dict[column_key]
                        for enum_value_ino in possible_synonyms:
                            col_value = enum_value_ino['col_value'].lower()
                            if col_value in sql:
                                enum_question_values = enum_value_ino['synonym_substitution_single'] + enum_value_ino['synonym_substitution_phrases']
                                column_desc += " Possible synonyms: " + ", ".join(enum_question_values)
                    sql_column_info[table_name]["column_info"].append((table_name, column_name, column_type, column_desc))
    #### stringify sql column info
    sql_column_info_str = ""
    for table_name, other_info in sql_column_info.items():
        table_desc = other_info['table_desc']
        column_info = other_info['column_info']
        sql_column_info_str += "Table: {}: {}\n".format(table_name, table_desc)
        for column_info_item in column_info:
            sql_column_info_str += "Column: {}: {}\n".format(column_info_item[1], column_info_item[3])
        sql_column_info_str += "\n"
    return sql_column_info_str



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
    reponses = call_llm_concurrent(aug_queries, api_base, api_key)
    for response in reponses:
        try:
            json_data = parse_to_json(response)
            json_data['db_name'] = db_name
            aug_qa_pairs.append(json_data)
        except Exception as e:
            print(e)
            continue
    aug_on_colum_name_path = os.path.join(db_aug_folder, "aug_on_colum_name.json")
    with open(aug_on_colum_name_path, 'w') as f:
        json.dump(aug_qa_pairs, f, indent=4)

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
    reponses = call_llm_concurrent(aug_queries, api_base, api_key)
    for response in reponses:
        try:
            json_data = parse_to_json(response)
            json_data['db_name'] = db_name
            aug_qa_pairs.append(json_data)
        except Exception as e:
            print(e)
            continue
    aug_on_filter_value_path = os.path.join(db_aug_folder, "aug_on_filter_value.json")
    with open(aug_on_filter_value_path, 'w') as f:
        json.dump(aug_qa_pairs, f, indent=4)
    return aug_qa_pairs

def augment_qa_pairs_on_question_style(db_name, qa_list, schema_path, root_folder,style_num=3):




    all_schema_info = json.load(open(schema_path, "r"))
    db_schema = all_schema_info[db_name]['schema']
    db_folder = os.path.join(root_folder, db_name)
    if not os.path.exists(db_folder):
        os.mkdir(db_folder)
    db_aug_folder = os.path.join(db_folder, "aug")
    if not os.path.exists(db_aug_folder):
        os.mkdir(db_aug_folder)

    db_kg_folder = os.path.join(db_folder, "kg")
    col_abbrevation_path = os.path.join( db_kg_folder, "column_abbreviation.json")
    with open(col_abbrevation_path, 'r') as f:
        enum_column_dict = json.load(f)
    question_style_transform_list = []
    for qa in qa_list:
        question = qa['question']
        sql = qa['sql']
        column_info = get_sql_column_info(sql, db_schema, enum_column_dict)
        selected_style = random.sample(list(style2desc.keys()), style_num)
        for style in selected_style:
            print(style)
            style_info = style2desc[style]
            # print(style_info)
            input_item = {
                "schema": column_info,
                "question": question,
                "sql": sql,
                "style": style_info
            }
            style_prompt = QUESTION_STYLE_TRANSFORM_PROMPT.format(**input_item)
    pass
