#!/bin/bash

# ----------- 固定参数（必须传入） ------------
INFERENCE_INPUT=/public/qth/text2sql_inference/output/main/bird_add_kg/sft_cot_format_list.json           # 推理输入文件，如：/path/to/inference_input.json
DB_FOLDER_PATH=/public/qth/data/sft_data_collections/bird/dev/dev_databases/            # 数据库目录，如：/path/to/dev_databases/
OUTPUT_BASE=/public/qth/text2sql_inference/infer_res/main_res              # 输出基目录，如：./output_dir/
GT_PATH=/public/qth/text2sql_inference/infer_res/bird_dev/deepseek/sft_sampling/dev_gold.sql                   # 参考 SQL 标签路径文件（会复制到 infer_output 目录下）

export CUDA_VISIBLE_DEVICES=0
MODEL_TYPE=qwen_cot_sft                # 模型类型（用于路径/命名），如：qwen、llama等
BASEMODEL=/public/qth/models/Qwen2.5-Coder-7B-Instruct                # 基础模型路径
LORA_ADAPTER="/public/qth/text2sql_inference/LLaMA-Factory/saves/brid_cot/lora/sft"             # LoRA adapter 路径          # LoRA adapter 路径


# ----------- 推理参数 -------------------------
MAX_LENGTH=4096
TEMPERATURE=0.1
TOP_P=0.9

# ----------- 输出目录 -------------------------
INFER_OUTPUT="${OUTPUT_BASE}/${MODEL_TYPE}/infer/"
EVAL_LOG_DIR="${INFER_OUTPUT}/log"

# ----------- 创建输出路径 ---------------------
mkdir -p "$INFER_OUTPUT"
mkdir -p "$EVAL_LOG_DIR"

# ----------- 推理过程 -------------------------
echo "🚀 Starting inference..."
echo "Model        : $BASEMODEL"
echo "LoRA Adapter : $LORA_ADAPTER"
echo "Input        : $INFERENCE_INPUT"
echo "Output Dir   : $INFER_OUTPUT"

EVAL_DATA_FILE="${OUTPUT_BASE}/${MODEL_TYPE}/infer/predict_dev.json"
# ----------- 创建输出路径 ---------------------
mkdir -p "$INFER_OUTPUT"
mkdir -p "$EVAL_LOG_DIR"

# ----------- 推理过程 -------------------------
if [ -f "$EVAL_DATA_FILE" ]; then
  echo "⚠️  File '$EVAL_DATA_FILE' already exists. Skipping inference."
else
  echo "🚀 Starting inference..."
  echo "Model        : $BASEMODEL"
  echo "LoRA Adapter : $LORA_ADAPTER"
  echo "Input        : $INFERENCE_INPUT"
  echo "Output Dir   : $INFER_OUTPUT"

  python ./inference/inference_greedy.py \
  --model_name "$BASEMODEL" \
  --lora_path "$LORA_ADAPTER" \
  --max_length $MAX_LENGTH \
  --temperature $TEMPERATURE \
  --top_p $TOP_P \
  --input_file_path "$INFERENCE_INPUT" \
  "$INFER_OUTPUT"

  echo "✅ Inference completed."
fi

# ----------- 拷贝 GT 文件 ----------------------
echo "📦 Copying ground truth file to output dir..."
cp "$GT_PATH" "$INFER_OUTPUT"
echo "✅ Ground truth copied: $(basename "$GT_PATH")"

# ----------- 评估参数 -------------------------
NUM_CPUS=20
TIME_OUT=180
DATA_MODE="dev"
MODE_GT="gt"
MODE_PREDICT="gpt"
LOG_FILE="${EVAL_LOG_DIR}/eval.log"

# ----------- 评估过程 -------------------------
echo "🚀 Starting evaluation..."
echo "  DB Root     : $DB_FOLDER_PATH"
echo "  Predict Path: $INFER_OUTPUT"
echo "  Log File    : $LOG_FILE"

python -u ./src/evaluation.py \
  --db_root_path "$DB_FOLDER_PATH" \
  --predicted_sql_path "$INFER_OUTPUT" \
  --ground_truth_path "$INFER_OUTPUT" \
  --data_mode "$DATA_MODE" \
  --num_cpus "$NUM_CPUS" \
  --time_out "$TIME_OUT" \
  --mode_gt "$MODE_GT" \
  --mode_predict "$MODE_PREDICT" \
  2>&1 | tee "$LOG_FILE"

echo "✅ Evaluation completed."
