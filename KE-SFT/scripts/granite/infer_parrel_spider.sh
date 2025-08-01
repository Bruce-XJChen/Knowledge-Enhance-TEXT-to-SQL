#!/bin/bash

# 共用参数
MODEL_NAME="/public/qth/models/Qwen2.5-Coder-7B-Instruct"
MAX_LENGTH=4096
TEMPERATURE=0.8
TOP_P=0.9
INPUT_FILE_PATH="/public/qth/text2sql_inference/output/spider_dev/sft_format_list.json"

# 定义实验配置数组
declare -a EXPERIMENTS=(
  "0 ./inference/inference_greedy.py    /public/qth/text2sql_inference/LLaMA-Factory/saves/bird_sft_qwen/lora/sft        ./infer_res/spider_dev/qwen/sft_greedy"
  "1 ./inference/inference_sampling.py  /public/qth/text2sql_inference/LLaMA-Factory/saves/bird_sft_qwen/lora/sft        ./infer_res/spider_dev/qwen/sft_sampling"
  "2 ./inference/inference_greedy.py    /public/qth/text2sql_inference/LLaMA-Factory/saves/bird_syn_sft_qwen/lora/sft    ./infer_res/spider_dev/qwen/syn_greedy"
  "3 ./inference/inference_sampling.py  /public/qth/text2sql_inference/LLaMA-Factory/saves/bird_syn_sft_qwen/lora/sft    ./infer_res/spider_dev/qwen/syn_sampling"
)

for EXP in "${EXPERIMENTS[@]}"; do
  set -- $EXP
  CUDA=$1
  SCRIPT=$2
  LORA_PATH=$3
  OUTPUT_FOLDER=$4

  echo "Launching on GPU $CUDA: $SCRIPT with $LORA_PATH"
  CUDA_VISIBLE_DEVICES=$CUDA python $SCRIPT \
    --model_name "$MODEL_NAME" \
    --lora_path "$LORA_PATH" \
    --max_length $MAX_LENGTH \
    --temperature $TEMPERATURE \
    --top_p $TOP_P \
    --input_file_path "$INPUT_FILE_PATH" \
    "$OUTPUT_FOLDER" &

done

wait
echo "All experiments finished."