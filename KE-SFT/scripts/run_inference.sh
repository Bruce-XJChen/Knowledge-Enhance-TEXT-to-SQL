#!/bin/bash

# 设置默认参数
MODEL_NAME="/public/model/Qwen2.5-Coder-7B-SFT"
MAX_LENGTH=4096
TEMPERATURE=0.1
TOP_P=0.9
INPUT_FILE_PATH="/public/qth/text2sql_inference/output/science_dev/sft_format_list.json"
# 设置使用的GPU（第2张卡索引为1）
export CUDA_VISIBLE_DEVICES=0
# 设置实验参数列表（可变参数数组）
EXPERIMENT_IDS=( 0 0.2 0.4  0.6 0.8 1)  # 自由替换为你的实验编号，比如 -1、1000 等

# 遍历每个实验设置
for ID in "${EXPERIMENT_IDS[@]}"; do
  LORA_PATH="/public/qth/text2sql_inference/LLaMA-Factory/saves/science_train_qwen2.5_rate_${ID}/lora/sft"
  OUTPUT_FOLDER="./infer_res/science_rate/${ID}/"

  echo "Running experiment with ID: ${ID}"
  echo "LORA_PATH: $LORA_PATH"
  echo "OUTPUT_FOLDER: $OUTPUT_FOLDER"

  python ./inference/inference.py \
    --model_name "$MODEL_NAME" \
    --lora_path "$LORA_PATH" \
    --max_length $MAX_LENGTH \
    --temperature $TEMPERATURE \
    --top_p $TOP_P \
    --input_file_path "$INPUT_FILE_PATH" \
    "$OUTPUT_FOLDER"
done