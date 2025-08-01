import json
import sys
import os
import json
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import numpy as np
import os
import faiss
from transformers import AutoTokenizer, AutoModel
from model.embedding import get_query_embedding
from rank_bm25 import BM25Okapi
import torch
import pickle
from knowledge.skeleton import  extract_sql_skeleton


# def build_faiss_model(db_name,  root_folder, embedding_model, tokenizer ,use_metadata=True, use_representation=True, use_semantic=True):
#     db_folder = os.path.join(root_folder, db_name)
#     if not os.path.exists(db_folder):
#         os.mkdir(db_folder)
#     db_kg_folder = os.path.join(db_folder, "kg")
#     if not os.path.exists(db_kg_folder):
#         os.mkdir(db_kg_folder)
#     kg_list = []
#     if use_metadata:
#         column_content_save_file = os.path.join(db_kg_folder, "column_content.json")
#         with open(column_content_save_file, "r") as f:
#             column_content_knowledge = json.load(f)
#             for table_name, column_content in column_content_knowledge.items():
#                 kg_list.append(f"{table_name}:\t{column_content}")
#     if use_semantic:
#         semantic_save_file = os.path.join(db_kg_folder, "semantic_knowledge.json")
#         with open(semantic_save_file, "r") as f:
#             semantic_knowledge = json.load(f)
#         for keyword , value in semantic_knowledge.items():
#             kg_list.append(f"{keyword}:\n{value}")
#
#     if use_representation:
#         representation_save_file = os.path.join(db_kg_folder, "representive_sql.json")
#         with open(representation_save_file, "r") as f:
#             representive_sql = json.load(f)
#         for qa in representive_sql:
#             kg_list.append(f"Q: {qa['question']}\nA: {qa['sql']}")
#
#     ####vectorize kg_list
#     device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
#     knowlege_vector = []
#     for knowledge in kg_list:
#         embedding = get_query_embedding(knowledge, tokenizer, embedding_model, device)
#         knowlege_vector.append(embedding)
#     knowlege_vector = np.array(knowlege_vector)
#     knowlege_vector = knowlege_vector.reshape(knowlege_vector.shape[0], -1)
#     #### building vector database
#     ### save knowledge vector
#     d = knowlege_vector.shape[1]
#     index = faiss.IndexFlatIP(d)
#     ### 将所有向量华的历史查询的问题添加到Faiss索引
#     index.add(knowlege_vector)
#     ### 将Faiss索引保存到本地
#     save_path = os.path.join(db_kg_folder,
#                              'faiss_index.faiss')
#     if os.path.exists(save_path):
#         os.remove(save_path)
#     faiss.write_index(index, save_path)
#
#     ### Save knowledge content aligned with vectors
#     kg_values_path = os.path.join(db_kg_folder, "kg_values.pkl")
#     with open(kg_values_path, "wb") as f:
#         pickle.dump(kg_list, f)

def build_faiss_model(db_name, root_folder, embedding_model, tokenizer,
                      use_metadata=True, use_representation=True, use_semantic=True):
    db_folder = os.path.join(root_folder, db_name)
    os.makedirs(db_folder, exist_ok=True)

    db_kg_folder = os.path.join(db_folder, "kg")
    os.makedirs(db_kg_folder, exist_ok=True)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # # Step 1: 加载列内容 (column_content.json)，可选，仅用于辅助信息（不向量化）
    # if use_metadata:
    #     column_content_save_file = os.path.join(db_kg_folder, "column_content.json")
    #     if os.path.exists(column_content_save_file):
    #         with open(column_content_save_file, "r") as f:
    #             column_content_knowledge = json.load(f)
    #     else:
    #         column_content_knowledge = {}

    # Step 1: 加载语义知识（DK_T）
    if use_semantic:
        semantic_save_file = os.path.join(db_kg_folder, "semantic_knowledge.json")
        if os.path.exists(semantic_save_file):
            with open(semantic_save_file, "r") as f:
                semantic_knowledge = json.load(f)

            dk_t_list = [f"{keyword}:\t{value}" for keyword, value in semantic_knowledge.items()]
            dk_t_vector = [
                get_query_embedding(item.split('\t')[0], tokenizer, embedding_model, device)
                for item in dk_t_list
            ]
            dk_t_vector = np.array(dk_t_vector).reshape(len(dk_t_vector), -1)

            dk_t_index = faiss.IndexFlatIP(dk_t_vector.shape[1])
            dk_t_index.add(dk_t_vector)

            faiss.write_index(dk_t_index, os.path.join(db_kg_folder, "DK_T_BERT.faiss"))
            with open(os.path.join(db_kg_folder, "DK_T_BERT.pkl"), "wb") as f:
                pickle.dump(dk_t_list, f)

    # Step 2: 加载代表性 SQL 示例（RQ_Q）
    if use_representation:
        representation_save_file = os.path.join(db_kg_folder, "representive_sql.json")
        if os.path.exists(representation_save_file):
            with open(representation_save_file, "r") as f:
                representive_sql = json.load(f)

            rq_q_list = [f"Q: {qa['question']}\nA: {qa['sql']}" for qa in representive_sql]
            rq_q_vector = [
                get_query_embedding(item.split('\n')[0], tokenizer, embedding_model, device)
                for item in rq_q_list
            ]
            rq_q_vector = np.array(rq_q_vector).reshape(len(rq_q_vector), -1)

            rq_q_index = faiss.IndexFlatIP(rq_q_vector.shape[1])
            rq_q_index.add(rq_q_vector)

            faiss.write_index(rq_q_index, os.path.join(db_kg_folder, "RQ_Q_BERT.faiss"))
            with open(os.path.join(db_kg_folder, "RQ_Q_BERT.pkl"), "wb") as f:
                pickle.dump(rq_q_list, f)


def build_bm25_model(db_name, root_folder, tokenizer,
                     use_metadata=True, use_representation=True, use_semantic=True):
    db_folder = os.path.join(root_folder, db_name)
    os.makedirs(db_folder, exist_ok=True)

    db_kg_folder = os.path.join(db_folder, "kg")
    os.makedirs(db_kg_folder, exist_ok=True)

    # Step 1: 构建 RQ_T（代表性问答）
    if use_representation:
        representation_save_file = os.path.join(db_kg_folder, "representive_sql.json")
        if os.path.exists(representation_save_file):
            with open(representation_save_file, "r") as f:
                representive_sql = json.load(f)

            rq_t_list = [f"Q: {qa['question']}\nA: {qa['sql']}" for qa in representive_sql]
            rq_t_tokenized = [tokenizer.tokenize(doc) for doc in rq_t_list]
            rq_t_bm25 = BM25Okapi(rq_t_tokenized)

            with open(os.path.join(db_kg_folder, "RQ_Q_BM25.pkl"), "wb") as f:
                pickle.dump({
                    "original_documents": rq_t_list,
                    "tokenized_documents": rq_t_tokenized,
                    "bm25_model": rq_t_bm25
                }, f)

    # Step 2: 构建 DK_L（语义知识）
    if use_semantic:
        semantic_save_file = os.path.join(db_kg_folder, "semantic_knowledge.json")
        if os.path.exists(semantic_save_file):
            with open(semantic_save_file, "r") as f:
                semantic_knowledge = json.load(f)

            dk_l_list = [f"{keyword}:\t{value}" for keyword, value in semantic_knowledge.items()]
            dk_l_tokenized = [tokenizer.tokenize(doc) for doc in dk_l_list]
            dk_l_bm25 = BM25Okapi(dk_l_tokenized)

            with open(os.path.join(db_kg_folder, "DK_T_BM25.pkl"), "wb") as f:
                pickle.dump({
                    "original_documents": dk_l_list,
                    "tokenized_documents": dk_l_tokenized,
                    "bm25_model": dk_l_bm25
                }, f)



if __name__ == "__main__":
    root_folder = "./data"
    schema_path = "/public/qth/data/OmniSQL-datasets/data/EHRSQL/schema.json"
    db_name = "eicu"
    embedding_model_path = "/public/qth/models/bert-base-uncased"
    tokenizer = AutoTokenizer.from_pretrained(embedding_model_path)
    embedding_model = AutoModel.from_pretrained(embedding_model_path)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    embedding_model.to(device)
    deepseek_tokenizer = AutoTokenizer.from_pretrained("/public/qth/models/Qwen2.5-Coder-7B-Instruct")
    ###all IN
    build_faiss_model(db_name, root_folder, embedding_model, tokenizer, use_metadata=True, use_representation=True, use_semantic=True)
    build_bm25_model(db_name, root_folder, deepseek_tokenizer, use_metadata=True, use_representation=True, use_semantic=True)




