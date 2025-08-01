#!/bin/bash
# 设置默认参数路径
TEST_DATA_PATH="/public/qth/text2sql_inference/output/ehrsql_dev/sft_format_list.json"
SAVE_FOLDER="./infer_res/ehrsql_alb/-1/"
API_PORT=8000

# 执行 Python 脚本
python ./inference/infer_by_api.py \
  --test_data_path "$TEST_DATA_PATH" \
  --save_folder "$SAVE_FOLDER" \
  --api_port "$API_PORT"