#!/bin/bash

export CLASSPATH=$CLASSPATH:/public/qth/lucene-backward-codecs-9.5.0.jar

# 公共路径不变
DB_CONTENT_INDEX_PATH="/public/qth/data/OmniSQL-datasets/data/EHRSQL/db_contents_index"
SCHEMA_PATH="/public/qth/data/OmniSQL-datasets/data/EHRSQL/schema.json"
DATA_ROOT_PATH="/public/qth/kg_sql/data/EHRSQL"
SIC_PATH="/public/qth/codes/sic_ckpts/sic_medicine"
TOKENIZE_PATH="/public/qth/models/Qwen2.5-Coder-7B-Instruct"

# 固定参数
MAX_KG_NUM=6
KG_RANKED=false
USE_QA=true
USE_DOMAIN=true
USE_ENHANCED_SCHEMA=true
USE_EVIDENCE=true
USE_CONTENT=true
USE_KG=true
SELECTED_TABLE_NUM=5
SELECTED_COL_NUM=12
MODE="train"

# 遍历不同的 rq_rate 值
RATES=(0.4 0.6 0.8)
MAX_JOBS=3
JOBS=0

for RATE in "${RATES[@]}"; do
  QA_PATH="/public/qth/kg_sql/exp/alb_rq_rate/ehrsql/ehrsql_rq_rate=${RATE}.json"
  OUTPUT_FOLDER="./output/alb_rq_rate/ehrsql_rate=${RATE}"

  echo "Running for RATE=$RATE"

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
    --mode "$MODE" &

  ((JOBS+=1))

  # 控制最大并发数
  if [[ $JOBS -ge $MAX_JOBS ]]; then
    wait
    JOBS=0
  fi
done

# 等待所有任务完成
wait
echo "All tasks finished."
