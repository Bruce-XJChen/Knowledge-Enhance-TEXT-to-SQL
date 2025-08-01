import json


from tqdm import tqdm

import argparse

def parse_arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument('--eval-path', type=str, default=None, help='')
    parser.add_argument('--schema-path', type=str, default=None, help='')
    parser.add_argument('--top-table-num', type=int, default=5)
    parser.add_argument('--top-column-num', type=int, default=8)
    parser.add_argument('--add-matched-column', action='store_true', help='Flag to add matched columns')
    return parser.parse_args()


if __name__ == '__main__':
    args = parse_arguments()
    eval_path = args.eval_path
    top_table_num = args.top_table_num
    top_column_num = args.top_column_num
    add_matched_column = args.add_matched_column
    schema_path = args.schema_path
    with open(schema_path, 'r') as f:
        all_db_schema = json.load(f)
    with open(eval_path, 'r') as f:
        eval_data = json.load(f)
    labels = []
    for data in tqdm(eval_data,total=len(eval_data)):
        db_id = data['db_id']
        db_schema = all_db_schema[db_id]
        gt_columns = data['schema_gt']
        pred_table_index = data['pred_table_index'][:top_table_num]
        pred_column_index = data['pred_column_index'][:top_table_num]
        pred_columns = []

        table_names = [table["table_name"] for table in db_schema["schema"]["schema_items"]]
        column_names = [table["column_names"] for table in db_schema["schema"]["schema_items"]]
        for table_idx, column_indices in zip(pred_table_index, pred_column_index):
            table_name = table_names[table_idx]
            for column_idx in column_indices[:top_column_num]:
                column_name = column_names[table_idx][column_idx]
                pred_columns.append(f"{table_name}.{column_name}")
        if add_matched_column:
            matched_contents = data["matched_contents"]
            pred_columns.extend(list(matched_contents.keys()))
        ### 检查GT column 是不是 pre_columns 的子集
        label = set(gt_columns).issubset(set(pred_columns))
        labels.append(label)
    slr = sum(labels) / len(labels)
    print("In top table num:",top_table_num, "\nIn top column num:",top_column_num, "Add matched column:", add_matched_column)
    print("Schema Liking Recall(slr)", slr)



