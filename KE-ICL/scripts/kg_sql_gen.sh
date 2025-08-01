#!/bin/bash

# 设置变量（可根据需要修改）
SCHEMA_PATH="./data/train_schemav2.json"
DB_FOLDER_PATH="./data/sft_data_collections/bird/train/train_databases"
ROOT_PATH="./data/bird_train"
HISTORY_QUERY_PATH="./data/sft_data_collections/bird/train/train.json"

# 可选参数
HISTORY_SAMPLE_NUM=800
AUG_SQL_MAX_NUM=3000
AUG_COL_NUM=1
AUG_VALUE_NUM=1
AUG_QUESTION_MAX_NUM=3000
AUG_STYLE_NUM=2
MODE="kg"  # 可选：all 或 kg

#
for db_dir in "$DB_FOLDER_PATH"/*; do
  if [ -d "$db_dir" ]; then
    DB_NAME=$(basename "$db_dir")
    DB_PATH="./data/sft_data_collections/bird/train/train_databases/$DB_NAME/$DB_NAME.sqlite"

    echo "正在处理数据库: $DB_NAME"

    # 运行 Python 脚本
    python ./src/kg_sql_gen.py \
      --db_name "$DB_NAME" \
      --schema_path "$SCHEMA_PATH" \
      --db_path "$DB_PATH" \
      --root_path "$ROOT_PATH" \
      --history_query_path "$HISTORY_QUERY_PATH" \
      --history_sample_num $HISTORY_SAMPLE_NUM \
      --aug_sql_max_num $AUG_SQL_MAX_NUM \
      --aug_col_num $AUG_COL_NUM \
      --aug_value_num $AUG_VALUE_NUM \
      --aug_question_max_num $AUG_QUESTION_MAX_NUM \
      --aug_style_num $AUG_STYLE_NUM \
      --mode "$MODE"
  fi
done
