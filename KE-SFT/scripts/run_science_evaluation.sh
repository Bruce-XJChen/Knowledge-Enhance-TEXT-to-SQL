#!/bin/bash
num_cpus=16
time_out=180
mode_gt="gt"
mode_predict="gpt"
diff_json_path=""
echo "all data mode";
db_root_path="/public/qth/data/OmniSQL-datasets/data/sciencebenchmark/databases/"
data_mode="dev"
predicted_sql_path="/public/qth/text2sql_inference/infer_res/science_dev/qwen_sft/infer/"




##echo "all data mode"
python -u ./src/evaluation.py \
    --db_root_path ${db_root_path} \
    --predicted_sql_path ${predicted_sql_path} \
    --data_mode ${data_mode} \
    --ground_truth_path ${predicted_sql_path} \
    --num_cpus ${num_cpus} \
    --time_out ${time_out} \
    --mode_gt ${mode_gt} \
    --mode_predict ${mode_predict}


