#!/bin/bash

# 共用参数
MODEL_NAME="/public/model/granite-3.1-8b-instruct"
MAX_LENGTH=4096
TEMPERATURE=0.8
TOP_P=0.9

# 定义实验配置数组：每项格式为 "CUDA SCRIPT LORA_PATH OUTPUT_FOLDER INPUT_FILE_PATH"
declare -a EXPERIMENTS=(
  "0 ./inference/inference_greedy.py    ./text2sql_inference/LLaMA-Factory/saves/bird_sft_granite/lora/sft   ./infer_res/bird_dev/granite/sft_greedy  /public/qth/text2sql_inference/output/bird_dev2/sft_format_list.json"
  "1 ./inference/inference_greedy.py   ./text2sql_inference/LLaMA-Factory/saves/bird_syn_sft_granite/lora/sft   ./infer_res/bird_dev/granite/syn_greedy     /public/qth/text2sql_inference/output/bird_dev2/sft_format_list.json"
  "2 ./inference/inference_greedy.py    ./text2sql_inference/LLaMA-Factory/saves/bird_sft_granite/lora/sft   ./infer_res/spider_dev/granite/sft_greedy  /public/qth/text2sql_inference/output/spider_dev/sft_format_list.json"
  "3 ./inference/inference_greedy.py   .text2sql_inference/LLaMA-Factory/saves/bird_syn_sft_granite/lora/sft   ./infer_res/spider_dev/granite/syn_greedy     /public/qth/text2sql_inference/output/spider_dev/sft_format_list.json")

for EXP in "${EXPERIMENTS[@]}"; do
  set -- $EXP
  CUDA=$1
  SCRIPT=$2
  LORA_PATH=$3
  OUTPUT_FOLDER=$4
  INPUT_FILE_PATH=$5

  echo "Launching on GPU $CUDA: $SCRIPT with $LORA_PATH"
  CUDA_VISIBLE_DEVICES=$CUDA python $SCRIPT \
    --model_name "$MODEL_NAME" \
    --max_length $MAX_LENGTH \
    --temperature $TEMPERATURE \
    --top_p $TOP_P \
    --input_file_path "$INPUT_FILE_PATH" \
    "$OUTPUT_FOLDER" &

done

wait
echo "All experiments finished."
