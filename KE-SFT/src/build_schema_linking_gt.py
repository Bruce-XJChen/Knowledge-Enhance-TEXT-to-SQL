import json
from sql_metadata import Parser

from tqdm import tqdm
import argparse


def parse_args():
    parser = argparse.ArgumentParser()
    # 修改这里，使用 --qa-data-path 等命名参数
    parser.add_argument('--qa-data-path', type=str, help='Path to the QA data file')
    parser.add_argument('--db-schema-path', type=str, default='', help='Path to the DB schema file')
    parser.add_argument('--output-path', type=str, default='', help='Path to the output file')
    return parser.parse_args()


def build_schema_linking_gt(qa_data_path, db_schema_path, output_path):
    with open(qa_data_path, 'r', encoding='utf-8') as f:
        qa_data = json.load(f)
    with open(db_schema_path, 'r', encoding='utf-8') as f:
        all_db_schema = json.load(f)
    for qa in tqdm(qa_data,  total=len(qa_data)  ,desc='Building schema linking gt'):
        question = qa['question']
        db_id = qa['db_id']
        sql = qa['sql']
        db_schema = all_db_schema[db_id]

        try:
            sql_tokens = [token.value for token in Parser(qa["sql"].lower()).tokens]
        except Exception as e:
            sql_tokens = qa["sql"].lower().split()

        gt_truth = []
        for table_info in db_schema["schema"]["schema_items"]:
            table_name = table_info["table_name"]
            if table_name not in sql_tokens and  '`' + table_name + '`' not  in sql_tokens:
                continue
            column_names = table_info["column_names"]
            for column_name in column_names:
                if column_name in sql_tokens or "`" + column_name + "`" in sql_tokens:
                    gt_truth.append(f"{table_name}.{column_name}")
        qa['schema_gt'] = gt_truth
    ### save to origin
    with open(output_path, 'w', encoding='utf') as f:
        json.dump(qa_data, f, ensure_ascii=False, indent=4)


if __name__ == '__main__':
    args = parse_args()
    build_schema_linking_gt(args.qa_data_path, args.db_schema_path, args.output_path)


