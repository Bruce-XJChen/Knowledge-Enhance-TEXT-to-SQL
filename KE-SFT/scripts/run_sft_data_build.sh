#!/bin/bash
export CLASSPATH=$CLASSPATH:/public/qth/lucene-backward-codecs-9.5.0.jar
# 设置默认参数路径
QA_PATH="/public/qth/data/OmniSQL-datasets/data/sciencebenchmark/dev.json"
DB_CONTENT_INDEX_PATH="/public/qth/data/OmniSQL-datasets/data/sciencebenchmark/db_contents_index"
OUTPUT_FOLDER="./output/science_dev"
SCHEMA_PATH="/public/qth/data/OmniSQL-datasets/data/sciencebenchmark/schema.json"
DATA_ROOT_PATH="/public/qth/kg_sql/data/science"

SIC_PATH="/public/qth/models/sic_ckpts/sic_bird"
TOKENIZE_PATH="/public/qth/models/Qwen2.5-Coder-7B-Instruct"

USE_KG=true
USE_EVIDENCE=false
USE_CONTENT=true

SELECTED_TABLE_NUM=5
SELECTED_COL_NUM=12
MODE="eval"

# 执行 Python 脚本
python ./pipeline/sft_pipeline.py \
  --qa_path "$QA_PATH" \
  --db_content_index_path "$DB_CONTENT_INDEX_PATH" \
  --output_folder "$OUTPUT_FOLDER" \
  --schema_path "$SCHEMA_PATH" \
  --data_root_path "$DATA_ROOT_PATH" \
  --sic_path "$SIC_PATH" \
  --tokenize_path "$TOKENIZE_PATH" \
  $( [ "$USE_KG" == "true" ] && echo "--use_kg" ) \
  $( [ "$USE_EVIDENCE" == "true" ] && echo "--use_evidence" ) \
  $( [ "$USE_CONTENT" == "true" ] && echo "--use_content" ) \
  --selected_table_num "$SELECTED_TABLE_NUM" \
  --selected_col_num "$SELECTED_COL_NUM" \
  --mode "$MODE"
