import sys
import os
import yaml
import json
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import random
from knowledge.metadata import explain_table_and_column, get_db_content_abbrevation_various_expression
from knowledge.cluster import internal_qa_build, find_representive_sqls_in_querise
from knowledge.semantic import extract_semantic_knowledge
from knowledge.knowledge_base import build_faiss_model, build_bm25_model

from synthetic.template_pool import  sample_template_from_pool
from synthetic.qa_generation import generate_qa_pairs

from augment.rewrite import augment_qa_pairs_on_question_style, augument_sqls_on_selected_column , augument_sqls_on_condition_value
from utils.parse import  parse_args
from utils.input_normalize import normalize_qa_pair
import numpy as np
import os
import faiss
from transformers import AutoTokenizer, AutoModel
from model.embedding import get_query_embedding
from rank_bm25 import BM25Okapi
import torch
import pickle


def knowledge_pipline():
    args = parse_args()
    ### MetaData
    explain_table_and_column(args.db_name, args.schema_path, args.root_path)
    # get_db_content_abbrevation_various_expression(args.db_name, args.schema_path, args.root_path)

    ### cluster
    # assert args.history_query_path.endswith('.json') and os.path.exists(args.history_query_path)

    if args.history_query_path != "":
        with open(args.history_query_path, "r") as f:
            history_query = json.load(f)
        history_query = normalize_qa_pair(history_query)
        history_query = [qa for qa in history_query if qa['db_name'] == args.db_name]
        ### randomly select
        sample_hist_num = min(len(history_query), args.history_sample_num)
        history_query = random.sample(history_query, sample_hist_num)
    else:
        history_query = []

    if len(history_query) < 1000:
         scene_queries = internal_qa_build(args.db_name, args.schema_path, args.db_path, args.root_path)
    # print(scene_queries)
    questions_list = []
    for scene, qa_list in scene_queries.items():
        for qa in qa_list:
            qa['db_id'] = args.db_name
        questions_list.extend(qa_list)
    questions_list = normalize_qa_pair(questions_list) + history_query
    print(questions_list[0])
    print("history query num", len(history_query))
    print(questions_list[-1])
    find_representive_sqls_in_querise(questions_list, args.db_name, args.schema_path, args.root_path)
    ### Semantic knowledge
    extract_semantic_knowledge(questions_list, args.db_name, args.schema_path, args.root_path)

    ### building knowledge base
    embedding_model_path = "/public/qth/models/bert-base-uncased"
    tokenizer = AutoTokenizer.from_pretrained(embedding_model_path)
    embedding_model = AutoModel.from_pretrained(embedding_model_path)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    embedding_model.to(device)
    deepseek_tokenizer = AutoTokenizer.from_pretrained("/public/qth/models/Qwen2.5-Coder-7B-Instruct")
    build_faiss_model(args.db_name, args.root_path, embedding_model, tokenizer)
    build_bm25_model(args.db_name, args.root_path, deepseek_tokenizer)


def synthetic_pipline():
    args = parse_args()
    sample_template_from_pool(args.db_name, args.root_path, alpha=10, sample_num=4000)
    generate_qa_pairs(args.db_name, args.schema_path, args.db_path, args.root_path)



def augment_pipline():
    args = parse_args()
    aug_col_num = args.aug_col_num
    aug_value_num = args.aug_value_num
    aug_question_max_num = args.aug_question_max_num
    aug_sql_max_num = args.aug_sql_max_num
    db_folder = os.path.join(args.root_path, args.db_name)
    if not os.path.exists(db_folder):
        os.mkdir(db_folder)
    db_aug_folder = os.path.join(db_folder, "aug")
    if not os.path.exists(db_aug_folder):
        os.mkdir(db_aug_folder)
    ####gen_aug_on his queries




    def aug_on_qa_pair(qa_pair, data_type):

        if len(qa_pair) > aug_sql_max_num:
            qa_pair = random.sample(qa_pair, aug_sql_max_num)
        aug_query_on_col = []
        for i in range(aug_col_num):
            aug_on_column_qas = augument_sqls_on_selected_column(args.db_name,qa_pair, args.schema_path, args.root_path)
            aug_query_on_col.extend(aug_on_column_qas)
        aug_on_filter_value_path = os.path.join(db_aug_folder, f"{data_type}_on_col_name.json")
        with open(aug_on_filter_value_path, 'w') as f:
            json.dump(aug_query_on_col, f, indent=4)

        aug_query_on_value = []
        for i in range(aug_value_num):
            aug_query_on_value = augument_sqls_on_condition_value(args.db_name, qa_pair, args.schema_path, args.root_path)
            aug_query_on_value.extend(aug_query_on_value)
        aug_on_filter_value_path = os.path.join(db_aug_folder, f"{data_type}_on_filter_value.json")
        with open(aug_on_filter_value_path, 'w') as f:
            json.dump(aug_query_on_value, f, indent=4)

        ### question_style
        total_qa_pair = qa_pair + aug_query_on_col + aug_query_on_value
        if len(total_qa_pair) > aug_question_max_num:
            total_qa_pair = random.sample(total_qa_pair, aug_question_max_num)

        aug_on_question_qas =  augment_qa_pairs_on_question_style(args.db_name, total_qa_pair, args.schema_path, args.root_path, args.aug_style_num )
        aug_on_question_path = os.path.join(db_aug_folder, f"{data_type}_aug_on_question_style.json")
        with open(aug_on_question_path, 'w') as f:
            json.dump(aug_on_question_qas, f, indent=4)
    print("history query path",args.history_query_path)
    if args.history_query_path != "":
        assert args.history_query_path.endswith('.json') and os.path.exists(args.history_query_path)
        with open(args.history_query_path, "r") as f:
            history_query = json.load(f)
        print("history query length: ", len(history_query))
        history_query = normalize_qa_pair(history_query)
        history_query = [qa for qa in history_query if qa['db_name'] == args.db_name]
        ### randomly select
        sample_hist_num = min(len(history_query), args.history_sample_num)
        history_query = random.sample(history_query, sample_hist_num)
        aug_on_qa_pair(history_query, "history")

    # ### syndata
    # db_syn_folder = os.path.join(db_folder, "syn")
    # ####
    # high_quality_qa_pair = os.path.join(db_syn_folder, "high_scored_qa_list.json")
    # with open(high_quality_qa_pair, 'r') as f:
    #     high_qa_pairs = json.load(f)
    # syn_qa_pair = []
    # for qa in high_qa_pairs:
    #     qa_item = {
    #         'question': qa['question'],
    #         'sql': qa['sql'],
    #         'db_name': args.db_name
    #     }
    #     syn_qa_pair.append(qa_item)
    # aug_on_qa_pair(syn_qa_pair, "syn")



def main():
    args = parse_args()
    print("KG SQL Generation Started")
    print(args.mode)
    db_folder = os.path.join(args.root_path, args.db_name)
    if not os.path.exists(db_folder):
        os.mkdir(db_folder)
    kg_final_data_path = os.path.join(args.root_path, args.db_name,"kg","kg_values.pkl")
    syn_final_data_path = os.path.join(args.root_path, args.db_name,"syn","high_scored_qa_list.json")
    # aug_final_data_path = os.path.join(args.root_path, args.db_name,"aug","aug_on_question_style.json")
    if args.mode == "all":
        # if os.path.exists(kg_final_data_path):
        #     print("KG SQL Generation Completed")
        # else:
        #     print("KG SQL Generation Started")
        #     knowledge_pipline()
        # if os.path.exists(syn_final_data_path): print("KG synthesis Completed")
        # else:
        #     print("KG synthesis Started")
        #     synthetic_pipline()

        augment_pipline()
    if args.mode == "kg":
        knowledge_pipline()


if __name__ == "__main__":
    main()






