#!/bin/bash
export CLASSPATH=$CLASSPATH:/public/qth/lucene-backward-codecs-9.5.0.jar
# 设置默认参数路径
QA_PATH="/public/qth/data/OmniSQL-datasets/data/sciencebenchmark/dev.json"
DB_CONTENT_INDEX_PATH="/public/qth/data/OmniSQL-datasets/data/sciencebenchmark/db_contents_index"
OUTPUT_FOLDER="./output/main_exp/science_origin"
SCHEMA_PATH="/public/qth/data/OmniSQL-datasets/data/sciencebenchmark/schema.json"
DATA_ROOT_PATH="/public/qth/kg_sql/data/science"
SIC_PATH="/public/qth/codes/sic_ckpts/sic_bird_with_kg"
TOKENIZE_PATH="/public/qth/models/Qwen2.5-Coder-7B-Instruct"
MAX_KG_NUM=10
KG_RANKED=false
USE_QA=false
USE_DOMAIN=false
USE_ENHANCED_SCHEMA=false
USE_EVIDENCE=true
USE_CONTENT=true
USE_KG=false
SELECTED_TABLE_NUM=5
SELECTED_COL_NUM=12
MODE="train"

# 执行 Python 脚本
python ./pipeline/sft_pipeline.py \
  --qa_path "$QA_PATH" \
  --db_content_index_path "$DB_CONTENT_INDEX_PATH" \
  --output_folder "$OUTPUT_FOLDER" \
  --schema_path "$SCHEMA_PATH" \
  --data_root_path "$DATA_ROOT_PATH" \
  --sic_path "$SIC_PATH" \
  --tokenize_path "$TOKENIZE_PATH" \
  $( [ "$USE_EVIDENCE" == "true" ] && echo "--use_evidence" ) \
  $( [ "$USE_CONTENT" == "true" ] && echo "--use_content" ) \
  $( [ "$USE_ENHANCED_SCHEMA" == "true" ] && echo "--use_enhanced_schema" ) \
  $( [ "$USE_QA" == "true" ] && echo "--use_qa" ) \
  $( [ "$USE_DOMAIN" == "true" ] && echo "--use_domain" ) \
  $( [ "$USE_KG" == "true" ] && echo "--use_kg" ) \
  $( [ "$KG_RANKED" == "true" ] && echo "--kg_ranked" ) \
  --selected_table_num "$SELECTED_TABLE_NUM" \
  --selected_col_num "$SELECTED_COL_NUM" \
  --max_kg_num "$MAX_KG_NUM" \
  --mode "$MODE"
