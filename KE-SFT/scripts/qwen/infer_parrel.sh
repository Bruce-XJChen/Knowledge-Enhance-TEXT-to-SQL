#!/bin/bash

# 共用参数
MODEL_NAME="/public/qth/models/Qwen2.5-Coder-7B-Instruct"
MAX_LENGTH=4096
TEMPERATURE=0.8
TOP_P=0.9

# 定义实验配置数组：每项格式为 "CUDA SCRIPT LORA_PATH OUTPUT_FOLDER INPUT_FILE_PATH"
declare -a EXPERIMENTS=(
  "0 ./inference/inference_greedy.py    /public/qth/text2sql_inference/LLaMA-Factory/saves/bird_sft_qwen_no_evidence/lora/sft   ./infer_res/bird_dev/qwen_alb/no_evidence_greedy  /public/qth/text2sql_inference/output/bird_dev_no_evidence/sft_format_list.json"
  "1 ./inference/inference_sampling.py  /public/qth/text2sql_inference/LLaMA-Factory/saves/bird_sft_qwen_no_evidence/lora/sft   ./infer_res/bird_dev/qwen/no_evidence_sampling     /public/qth/text2sql_inference/output/bird_dev_no_evidence/sft_format_list.json"
  "2 ./inference/inference_greedy.py    /public/qth/text2sql_inference/LLaMA-Factory/saves/bird_sft_qwen_no_kg/lora/sft/checkpoint-2000        ./infer_res/bird_dev/qwen_alb/no_kg_greedy         /public/qth/text2sql_inference/output/bird_dev_no_kg/sft_format_list.json"
  "3 ./inference/inference_sampling.py  /public/qth/text2sql_inference/LLaMA-Factory/saves/bird_sft_qwen_no_kg/lora/sft/checkpoint-2000        ./infer_res/bird_dev/qwen/no_kg_sampling           /public/qth/text2sql_inference/output/bird_dev_no_kg/sft_format_list.json"
)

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
