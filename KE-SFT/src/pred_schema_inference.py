import json
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

os.environ["TOKENIZERS_PARALLELISM"] = "true"

from model.classifer import  build_pred_index_origin
from utils.schema_item_filter import SchemaItemClassifierInference
import argparse
from tqdm import tqdm
import time
def parse_arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data-path', type=str, default='')
    parser.add_argument('--schema-path', type=str, default='')
    parser.add_argument('--sic-path', type=str, default='')
    parser.add_argument('--output-path', type=str, default='')
    return parser.parse_args()


if __name__ == '__main__':
    args = parse_arguments()
    sic_model = SchemaItemClassifierInference(args.sic_path)

    # 读取数据库 schema 和数据
    with open(args.schema_path, 'r') as f:
        all_db_schema = json.load(f)
    with open(args.data_path, 'r') as f:
        all_db_data = json.load(f)

    # 记录开始时间
    start_time = time.time()

    for qa in tqdm(all_db_data, desc='Parsing db data', total=len(all_db_data)):
        db_id = qa['db_id']
        question = qa['question']
        evidence = qa['evidence']
        qa['schema'] = all_db_schema[db_id]['schema']
        text = f"{evidence};{question}" if evidence != "" else f"{question}"
        input_table_index, input_column_index = build_pred_index_origin(text, qa, sic_model)
        qa['pred_table_index'] = input_table_index
        qa['pred_column_index'] = input_column_index
        ####
        pred_columns = []
        table_names = [table["table_name"] for table in qa["schema"]["schema_items"]]
        column_names = [table["column_names"] for table in qa["schema"]["schema_items"]]
        for table_idx, column_indices in zip(input_table_index, input_column_index):
            table_name = table_names[table_idx]
            pred_table_column = []
            for column_idx in column_indices:
                column_name = column_names[table_idx][column_idx]
                pred_table_column.append(f"{table_name}.{column_name}")
            pred_columns.append(pred_table_column)
        qa['pred_columns'] = pred_columns
        del qa['schema']

    # 记录结束时间
    end_time = time.time()

    # 计算总花费时间
    total_time = end_time - start_time
    avg_time_per_item = total_time / len(all_db_data) if len(all_db_data) > 0 else 0

    print(f"Total time spent on processing: {total_time:.4f} seconds.")
    print(f"Average time per item: {avg_time_per_item:.6f} seconds.")

    # 保存结果
    with open(args.output_path, 'w') as f:
        json.dump(all_db_data, f, indent=4, ensure_ascii=False)


