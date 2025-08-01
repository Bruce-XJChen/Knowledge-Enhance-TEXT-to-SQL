import json
from utils.db_utils import  get_matched_content_sequence, get_matched_knowledges_sequence
from tqdm import tqdm
from utils.db_schema import build_full_schema_info
import copy
from utils.prompt import *
import numpy as np

def convert_floats(obj):
    if isinstance(obj, list):
        return [convert_floats(i) for i in obj]
    elif isinstance(obj, dict):
        return {k: convert_floats(v) for k, v in obj.items()}
    elif isinstance(obj, np.floating):
        return float(obj)
    else:
        return obj
def format_qa(qa_path):
    try:
        with open(qa_path, 'r') as f:
            qas = json.load(f)
    except :
        qas = []
        json_strs = open(qa_path).readlines()
        for json_str in json_strs:
            json_str = json.loads(json_str)
            qas.append(json_str)
    #     print(len(qas))
    # print(qas[:3])
    ### check question . evidence, answer , db_id
    formated_qas = []
    ### record database name
    db_names = set()

    for qa in qas:
        db_name = ""
        question = ""
        sql = ""
        if 'db_name' in qa:
            db_name = qa['db_name']
        elif 'db_id' in qa:
            db_name = qa['db_id']
        elif 'instance_id' in qa:
            db_name = qa['instance_id']

        if 'question' in qa:
            question = qa['question']
        elif 'instruction' in qa:
            question = qa['instruction']
        elif "SpiderSynQuestion" in qa:
            question = qa['SpiderSynQuestion']
        else:
            question = ""

        if 'sql' in qa and not isinstance(qa['sql'], dict):
            sql = qa['sql']
        elif 'sql_query' in qa:
            sql = qa['sql_query']
        elif 'query' in qa:
            sql = qa['query']
        elif  'SQL' in qa:
            sql = qa['SQL']

        if 'evidence' in qa:
            evidence = qa['evidence']
        else:
            evidence = ""
        if question != "":
            new_qa = {
                "db_id": db_name,
                "question": question,
                "evidence": evidence,
                "text": f"{evidence};{question}",
                "sql": sql
            }
            formated_qas.append(new_qa)
            db_names.add(db_name)
    print(formated_qas[:3])
    return formated_qas,list(db_names)



def select_top_docs(qa, max_docs_num, need_qa, need_dk):
    # 创建一个包含所有文档及其来源和得分的列表
    combined = []

    # 添加 QA 文档及其分数
    if need_qa:
        for doc, score in zip(qa['QA_docs'], qa['QA_scores']):
            combined.append({'doc': doc, 'score': score, 'type': 'QA'})

    # 添加 DK 文档及其分数
    if need_dk:
        for doc, score in zip(qa['DK_docs'], qa['DK_scores']):
            combined.append({'doc': doc, 'score': score, 'type': 'DK'})

    # 按照 score 降序排序
    combined.sort(key=lambda x: float(x['score']), reverse=True)

    # 选择前 max_docs_num 个
    top_combined = combined[:min(max_docs_num, len(combined))]

    # 分别提取 QA 和 DK 类型的文档
    top_qa_docs = [item['doc'] for item in top_combined if item['type'] == 'QA']
    top_dk_docs = [item['doc'] for item in top_combined if item['type'] == 'DK']

    return top_qa_docs, top_dk_docs

def llamafactory_sft_format(qa_list, max_kg_num=10, need_content = True, need_qa_kg = True,  need_dk_kg= True, need_evidence=True, is_ranked = True ):
    """
    qa_list: list of
    {
        "db_id": db_name,
        "question": question
        "evidence": evidence
        "sql": sql,
        "text": text,
        "schema": schema,
        "matched_contents":xxx,
        "relevant_kg":xx ,
        }
    :param qa_list:
    :return:
    """
    sft_dataset = []
    for k, qa in enumerate(qa_list):
        content_sequence = get_matched_content_sequence(qa['matched_contents']) if need_content else ""
        if is_ranked:
            top_qa_docs, top_dk_docs = select_top_docs(qa, max_kg_num,need_qa_kg,need_dk_kg)
        else:
            top_qa_docs, top_dk_docs = qa['QA_docs'][:max_kg_num//2], qa['DK_docs'][max_kg_num//2]
        qa_kg = get_matched_knowledges_sequence(top_qa_docs) if need_qa_kg else ""
        domain_kg = get_matched_knowledges_sequence(top_dk_docs) if need_dk_kg else ""
        # extra_db_kg = get_matched_knowledges_sequence(qa['extra_db_content']) if need_dk_kg else ""
        schema_sequence = build_full_schema_info(copy.deepcopy(qa['schema']), need_column_content=True,
                                                             need_pk_indicator=True, shuffle=True)

        input_query = f"{qa['evidence']};{qa['question']}" if need_evidence else qa['question']
        prompt_item = {
            "schema": schema_sequence,
            "content": content_sequence,
            "input_query": input_query,
            "domain_kg": domain_kg,
            "qa_kg": qa_kg,
        }
        prefix_seq = SQL_GENERATION_PROMPT_V4.format(**prompt_item)
        sql = qa['sql']
        output_dict = {"sql": sql}

        output_json_str = json.dumps(output_dict, ensure_ascii=False)
        output_json_str = f"```json\n{output_json_str}\n```"
        dataset_item = {
            "id": k,
            "db_name": qa['db_id'],
            "instruction": prefix_seq,
            "output": output_json_str
        }
        sft_dataset.append(dataset_item)

    return sft_dataset


def build_cot_output(cot_list):
    steps = cot_list['reasoning_chain']
    final_sql = cot_list['final_sql']
    think_steps = []
    for k, step in enumerate(steps):
        key = step['step']
        value = step['content']
        think_steps.append(f"{k+1}. {key}\n{value}")
    think_steps_str = "\n".join(think_steps)
    return f"<think>{think_steps_str}\n<\\think> **Answer Query:** \n'''sql\n{final_sql}\n```"


def llamafactory_sft_cot_format(qa_list, max_kg_num=10, need_content = True, need_qa_kg = True,  need_dk_kg= True, need_evidence=True, is_ranked = True ):
    """
    qa_list: list of
    {
        "db_id": db_name,
        "question": question
        "evidence": evidence
        "sql": sql,
        "text": text,
        "schema": schema,
        "matched_contents":xxx,
        "relevant_kg":xx ,
        }
    :param qa_list:
    :return:
    """
    sft_dataset = []
    for k, qa in enumerate(qa_list):
        content_sequence = get_matched_content_sequence(qa['matched_contents']) if need_content else ""
        if 'QA_docs' in qa.keys():
            if is_ranked:
                top_qa_docs, top_dk_docs = select_top_docs(qa, max_kg_num,need_qa_kg,need_dk_kg)
            else:
                top_qa_docs, top_dk_docs = qa['QA_docs'][:max_kg_num//2], qa['DK_docs'][max_kg_num//2]
        else:
            top_qa_docs, top_dk_docs = [], []
            for kg in qa['relevant_kg']:
                if kg.startswith('Q:'):
                    top_qa_docs.append(kg)
                else:
                    top_dk_docs.append(kg)
        qa_kg = get_matched_knowledges_sequence(top_qa_docs) if need_qa_kg else ""
        domain_kg = get_matched_knowledges_sequence(top_dk_docs) if need_dk_kg else ""
        # extra_db_kg = get_matched_knowledges_sequence(qa['extra_db_content']) if need_dk_kg else ""
        schema_sequence = build_full_schema_info(copy.deepcopy(qa['schema']), need_column_content=True,
                                                             need_pk_indicator=True, shuffle=True)

        input_query = f"{qa['evidence']};{qa['question']}" if need_evidence else qa['question']
        prompt_item = {
            "schema": schema_sequence,
            "content": content_sequence,
            "input_query": input_query,
            "domain_kg": domain_kg,
            "qa_kg": qa_kg,
        }
        prefix_seq = SQL_GENERATION_COT_PROMPT.format(**prompt_item)

        try:
            # print(1)
            if "cot_list" in qa:
                output = build_cot_output(qa['cot_list'])
                # print(output)
                dataset_item = {
                    "id": k,
                    "db_name": qa['db_id'],
                    "instruction": prefix_seq,
                    "output": output
                }
            else:
                output = qa['sql']
                dataset_item = {
                    "id": k,
                    "db_name": qa['db_id'],
                    "instruction": prefix_seq,
                    "output": output
                }
        except:
            continue
            # print(output)

        sft_dataset.append(dataset_item)

    return sft_dataset