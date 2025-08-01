import json
import torch
import gc
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))


from transformers import AutoTokenizer, AutoModel,AutoModelForCausalLM,GenerationConfig
from model.classifer import build_filter_schema_on_index, build_pred_index
from utils.schema_item_filter import SchemaItemClassifierInference, filter_schema, filter_schema_trunc



def db_schema_linking(dataset, data_root_path, schema_path, sic_path, tokenize_path, use_kg, use_evidence, use_enhanced_schema,  mode, seletced_table_num=5, selected_col_num=12):
    all_schema_info = json.load(open(schema_path))
    tokenizer = AutoTokenizer.from_pretrained(tokenize_path)
    for data in dataset:
        db_name = data['db_id']
        if db_name in all_schema_info:
            data["schema"] = all_schema_info[db_name]['schema']

        #### ADD SCHEMA KNOWLEDGE
        if use_enhanced_schema:
            db_folder = os.path.join(data_root_path, db_name)
            enhacned_schema_info = os.path.join(db_folder, "kg", "column_content.json")
            with open(enhacned_schema_info, "r") as f:
                enhanced_schema = json.load(f)
            for table_info in data['schema']['schema_items']:
                table_name = table_info['table_name']
                column_names = table_info['column_names']
                column_desc = table_info['column_comments']
                new_column_desc = []
                for col_name, col_desc in zip(column_names, column_desc):
                    key = f"{table_name}.{col_name}".lower()
                    if key in enhanced_schema:
                        new_column_desc.append(enhanced_schema[key])
                    else:
                        new_column_desc.append(col_desc)
                table_info['column_comments'] = new_column_desc

    sic = SchemaItemClassifierInference(sic_path)
    if mode == "train":
        dataset = filter_schema_trunc(dataset, "train", sic, tokenizer, use_evidence, use_kg,
                                      seletced_table_num, selected_col_num)
    elif mode == "eval":
        dataset = filter_schema_trunc(dataset, "eval", sic, tokenizer, use_evidence,use_kg,
                                      seletced_table_num, selected_col_num)


    return dataset
