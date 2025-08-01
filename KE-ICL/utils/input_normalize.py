import json


def normalize_qa_pair(qa_pair):
    normalize_qa_pair_list = []
    for qa in qa_pair:
        ###question

        if 'question' not in qa:
            continue
        sql = ""
        if "sql" in qa:
            sql = qa['sql']
        if "sql_query" in qa:
            sql = qa['sql_query']
            del qa['sql_query']
        if "SQL" in qa:
            sql = qa['SQL']
            del qa['SQL']
        if "query" in qa:
            sql = qa['query']
            del qa['query']
        if "answer" in qa:
            sql = qa['answer']
        qa['sql'] = sql
        if "evidence" not in qa:
            qa['evidence'] = ""
        if 'db_id' in qa:
            qa['db_name'] = qa['db_id']
            del qa['db_id']
        new_qa = {
            "db_name": qa['db_name'] if 'db_name' in qa else qa['db_id'],
            "question": qa['question'],
            "sql": qa['sql']
        }
        normalize_qa_pair_list.append(new_qa)
    return normalize_qa_pair_list

