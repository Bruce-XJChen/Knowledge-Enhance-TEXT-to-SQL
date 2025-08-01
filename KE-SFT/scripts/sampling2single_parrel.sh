#!/bin/bash

set -e  # 一旦发生错误就停止执行
set -o pipefail

# 定义任务数组，每个任务是一个三元组：db_root, sample_file, output_path
declare -a tasks=(
  # BIRD - sft_sampling
#  "/public/qth/data/sft_data_collections/bird/dev/dev_database /public/qth/text2sql_inference/infer_res/bird_dev/qwen/sft_sampling/sampled_sqls.json /public/qth/text2sql_inference/infer_res/bird_dev/qwen/sft_sampling/predict_dev.json"

  # BIRD - syn_sampling
  "/public/qth/data/sft_data_collections/bird/dev/dev_databases /public/qth/text2sql_inference/infer_res/bird_dev/qwen_alb/no_evidence_sampling/sampled_sqls.json /public/qth/text2sql_inference/infer_res/bird_dev/qwen_alb/no_evidence_sampling/predict_dev.json"
  "/public/qth/data/sft_data_collections/bird/dev/dev_databases /public/qth/text2sql_inference/infer_res/bird_dev/qwen_alb/no_kg_sampling/sampled_sqls.json  /public/qth/text2sql_inference/infer_res/bird_dev/qwen_alb/no_kg_sampling/predict_dev.json"

#  # SPIDER - sft_sampling
#  "/public/qth/data/OmniSQL-datasets/data/spider/database /public/qth/text2sql_inference/infer_res/spider_dev/qwen/sft_sampling/sampled_sqls.json /public/qth/text2sql_inference/infer_res/spider_dev/qwen/sft_sampling/predict_dev.json"
#
#  # SPIDER - syn_sampling
#  "/public/qth/data/OmniSQL-datasets/data/spider/database /public/qth/text2sql_inference/infer_res/spider_dev/qwen/syn_sampling/sampled_sqls.json /public/qth/text2sql_inference/infer_res/spider_dev/qwen/syn_sampling/predict_dev.json"
)

echo "🚀 Starting batch processing..."

for task in "${tasks[@]}"; do
  set -- $task  # 拆分三元组为位置参数
  db_root=$1
  sample_file=$2
  output_path=$3

  echo "---------------------------------------------"
  echo "Running sampling2single.py with:"
  echo "  DB Root     : $db_root"
  echo "  Sample File : $sample_file"
  echo "  Output Path : $output_path"
  echo "---------------------------------------------"

  python ./src/sampling2single.py \
    --db-root "$db_root" \
    --sample-file "$sample_file" \
    --output-path "$output_path"

  echo "✅ Completed for $sample_file"
  echo
done

echo "🎉 All tasks completed successfully."