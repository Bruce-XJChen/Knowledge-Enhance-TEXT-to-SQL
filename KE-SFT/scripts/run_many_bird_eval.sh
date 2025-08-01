#!/bin/bash

# 评估参数配置
num_cpus=20
time_out=180
mode_gt="gt"
mode_predict="gpt"
data_mode="dev"

# 定义任务列表（每项为 db_root 和 predict 路径对）
declare -a eval_tasks=(
  #BIRD - SFT_GREEDY
#  "/public/qth/data/sft_data_collections/bird/dev/dev_databases/ /public/qth/text2sql_inference/infer_res/bird_dev/qwen/sft_greedy/"
#
#  # BIRD - sft_sampling
#  "/public/qth/data/sft_data_collections/bird/dev/dev_databases/ /public/qth/text2sql_inference/infer_res/bird_dev/qwen/sft_sampling/"
#  DEEPSEEK BIRD
  "/public/qth/data/sft_data_collections/bird/dev/dev_databases/ /public/qth/text2sql_inference/infer_res/bird_dev/deepseek/sft_greedy/"
  "/public/qth/data/sft_data_collections/bird/dev/dev_databases/ /public/qth/text2sql_inference/infer_res/bird_dev/deepseek/syn_greedy/"
  ## GRANITE BIRD
  "/public/qth/data/sft_data_collections/bird/dev/dev_databases/ /public/qth/text2sql_inference/infer_res/bird_dev/granite/sft_greedy/"
  "/public/qth/data/sft_data_collections/bird/dev/dev_databases/ /public/qth/text2sql_inference/infer_res/bird_dev/granite/syn_greedy/"

  ## QWEN ALBATION
  "/public/qth/data/sft_data_collections/bird/dev/dev_databases/ /public/qth/text2sql_inference/infer_res/bird_dev/qwen_alb/no_evidence_greedy/"
  "/public/qth/data/sft_data_collections/bird/dev/dev_databases/ /public/qth/text2sql_inference/infer_res/bird_dev/qwen_alb/no_kg_greedy/"

  #granite
#sft_sampling  #BIRD - syn_GREEDY
#  "/public/qth/data/sft_data_collections/bird/dev/dev_databases/ /public/qth/text2sql_inference/infer_res/bird_dev/qwen/syn_greedy/"
#
#  # BIRD - syn_sampling
#  "/public/qth/data/sft_data_collections/bird/dev/dev_databases/ /public/qth/text2sql_inference/infer_res/bird_dev/qwen/syn_sampling/"
#
#  # SPIDER - sft_greedy
#  "/public/qth/data/OmniSQL-datasets/data/spider/database/ /public/qth/text2sql_inference/infer_res/spider_dev/qwen/sft_greedy/"
#
#  # SPIDER - sft_sampling
#  "/public/qth/data/OmniSQL-datasets/data/spider/database/ /public/qth/text2sql_inference/infer_res/spider_dev/qwen/sft_sampling/"
#
#   # SPIDER - syn_greedy
#  "/public/qth/data/OmniSQL-datasets/data/spider/database/ /public/qth/text2sql_inference/infer_res/spider_dev/qwen/syn_greedy/"
#
#  # SPIDER - syn_sampling
#  "/public/qth/data/OmniSQL-datasets/data/spider/database/ /public/qth/text2sql_inference/infer_res/spider_dev/qwen/syn_sampling/"
)

echo "🚀 Starting evaluation..."

for task in "${eval_tasks[@]}"; do
  set -- $task
  db_root_path=$1
  predicted_sql_path=$2
  log_dir="${predicted_sql_path}/log"
  log_file="${log_dir}/eval.log"

  echo "---------------------------------------------"
  echo "Evaluating:"
  echo "  DB Root     : $db_root_path"
  echo "  Predict Path: $predicted_sql_path"
  echo "  Log File    : $log_file"
  echo "---------------------------------------------"

  # 创建日志目录
  mkdir -p "$log_dir"

  # 执行评估并重定向输出到日志
  python -u ./src/evaluation.py \
    --db_root_path "${db_root_path}" \
    --predicted_sql_path "${predicted_sql_path}" \
    --ground_truth_path "${predicted_sql_path}" \
    --data_mode "${data_mode}" \
    --num_cpus "${num_cpus}" \
    --time_out "${time_out}" \
    --mode_gt "${mode_gt}" \
    --mode_predict "${mode_predict}" \
    2>&1 | tee "${log_file}"

  echo "✅ Evaluation completed for $predicted_sql_path"
  echo
done

echo "🎉 All evaluations completed."
