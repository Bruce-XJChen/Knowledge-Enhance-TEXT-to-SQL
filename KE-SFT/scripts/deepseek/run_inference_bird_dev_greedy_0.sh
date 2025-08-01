#!/bin/bash

# 设置默认参数
MODEL_NAME="/public/model/deepseek-coder-7b-instruct-v1.5"
MAX_LENGTH=4096
TEMPERATURE=0.1
TOP_P=0.9
INPUT_FILE_PATH="/public/qth/text2sql_inference/output/bird_dev/sft_format_list.json"
# 设置使用的GPU（第2张卡索引为1）
export CUDA_VISIBLE_DEVICES=0
# 设置实验参数列表（可变参数数组）

LORA_PATH="/public/qth/text2sql_inference/LLaMA-Factory/saves/bird_sft_deepseek/lora/sft"
OUTPUT_FOLDER="./infer_res/bird_dev/deepseek/greedy"

echo "Running experiment with ID: ${ID}"
echo "LORA_PATH: $LORA_PATH"
echo "OUTPUT_FOLDER: $OUTPUT_FOLDER"

python ./inference/inference_greedy.py \
  --model_name "$MODEL_NAME" \
  --lora_path "$LORA_PATH" \
  --max_length $MAX_LENGTH \
  --temperature $TEMPERATURE \
  --top_p $TOP_P \
  --input_file_path "$INPUT_FILE_PATH" \
  "$OUTPUT_FOLDER"