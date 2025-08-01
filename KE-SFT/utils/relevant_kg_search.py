import json
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))


os.environ["TOKENIZERS_PARALLELISM"] = "true"
from transformers import AutoTokenizer, AutoModel
from model.embedding import get_query_embedding
import torch
import numpy as np
from tqdm import tqdm
import pickle
import faiss
from rerank.base import Query, Text
from rerank.transformer import MonoBERT

# 全局缓存
MONOBERT_MODEL = None
MONOBERT_TOKENIZER = None
BM25_TOKENIZER = None
EMBEDDING_MODEL = None
EMBEDDING_TOKENIZER = None
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


def get_shared_models():
    global MONOBERT_MODEL, MONOBERT_TOKENIZER, BM25_TOKENIZER
    global EMBEDDING_MODEL, EMBEDDING_TOKENIZER

    if MONOBERT_MODEL is None:
        # monobert = MonoBERT.get_model("/public/model/monobert-large-msmarco", device=DEVICE)
        # mono_tokenizer = MonoBERT.get_tokenizer("/public/model/bert-large-uncased")
        # MONOBERT_MODEL = MonoBERT(monobert, mono_tokenizer)
        MONOBERT_MODEL = None

    if BM25_TOKENIZER is None:
        BM25_TOKENIZER = AutoTokenizer.from_pretrained("/public/qth/models/Qwen2.5-Coder-7B-Instruct")

    if EMBEDDING_MODEL is None:
        EMBEDDING_TOKENIZER = AutoTokenizer.from_pretrained("/public/qth/models/bert-base-uncased")
        EMBEDDING_MODEL = AutoModel.from_pretrained("/public/qth/models/bert-base-uncased").to(DEVICE)


_loaded_models = {}

# def filter_search_wrapper(db_name, root_folder):
#     get_shared_models()
#     if db_name not in _loaded_models:
#         # 初次加载该 db_name 的模型资源
#         db_folder = os.path.join(root_folder, db_name)
#         db_kg_folder = os.path.join(db_folder, "kg")
#         try:
#             # 加载资源
#             # Load BM25
#             bm25_file = os.path.join(db_kg_folder, "bm25_model.pkl")
#             with open(bm25_file, "rb") as f:
#                 bm25_data = pickle.load(f)
#             # Load FAISS index
#             faiss_file = os.path.join(db_kg_folder, "faiss_index.faiss")
#             faiss_index = faiss.read_index(faiss_file)
#             # Load KG values (语料)
#             with open(os.path.join(db_kg_folder, "kg_values.pkl"), "rb") as f:
#                 kg_values = pickle.load(f)  # List[str] 与向量顺序一一对应
#         except Exception as e:
#             print(f"Error loading resources for {db_name}: {e}")
#             return None
#
#         rerank_model = MONOBERT_MODEL
#         deepseek_tokenizer = BM25_TOKENIZER
#         embedding_tokenizer = EMBEDDING_TOKENIZER
#         embedding_model = EMBEDDING_MODEL
#         device = DEVICE
#         _loaded_models[db_name] = {
#             "bm25": bm25_data,
#             "faiss": faiss_index,
#             "kg_values": kg_values,
#             "reranker": rerank_model,
#             "bm25_tokenizer": deepseek_tokenizer,
#             "embedding_tokenizer": embedding_tokenizer,
#             "embedding_model": embedding_model,
#             "device": device,
#         }
#
#     model_data = _loaded_models[db_name]
#
#     def tokenize(text):
#         return model_data["bm25_tokenizer"].tokenize(text)
#
#     def search_relevant_kg(query, top_k=5, rerank_k=5):
#         bm25 = model_data["bm25"]['bm25_model']
#         tokenized_query = tokenize(query)
#         bm25_scores = np.array(bm25.get_scores(tokenized_query)).astype(np.float32)
#         norm_bm25_scores = bm25_scores / (bm25_scores.sum() + 1e-8)
#
#         with torch.no_grad():
#             inputs = model_data["embedding_tokenizer"](query, return_tensors="pt", truncation=True, max_length=512).to(
#                 model_data["device"])
#             outputs = model_data["embedding_model"](**inputs)
#             query_embedding = outputs.last_hidden_state[:, 0, :].cpu().numpy().astype("float32")
#
#         D, I = model_data["faiss"].search(query_embedding, model_data["faiss"].ntotal)
#         embedding_scores = D[0]
#         if isinstance(model_data["faiss"], faiss.IndexFlatL2):
#             embedding_scores = -embedding_scores
#
#         norm_embedding_scores = (embedding_scores - np.min(embedding_scores)) / (
#                     np.max(embedding_scores) - np.min(embedding_scores) + 1e-8)
#         combined_scores = 0.3 * norm_bm25_scores + norm_embedding_scores
#
#         sorted_indices = np.argsort(combined_scores)[::-1]
#         top_rerank_k_indices = sorted_indices[:rerank_k]
#         top_rerank_k_documents = list(dict.fromkeys([model_data["kg_values"][i] for i in top_rerank_k_indices]))
#         if top_k <= rerank_k:
#             # print(top_rerank_k_indices)
#             return top_rerank_k_documents[:top_k], [float(f"{combined_scores[i]:f}") for i in top_rerank_k_indices[:top_k]]
#         reranked = model_data["reranker"].rerank(Query(query), [Text(doc) for doc in top_rerank_k_documents])
#         reranked_docs = [reranked[i].text for i in range(min(top_k, len(reranked)))]
#         scores = [float(f"{reranked[i].score:f}") for i in range(min(top_k, len(reranked)))]
#
#         return reranked_docs, scores
#
#     return search_relevant_kg
def filter_search_wrapper(db_name, root_folder):

    get_shared_models()
    if db_name not in _loaded_models:
        db_folder = os.path.join(root_folder, db_name)
        db_kg_folder = os.path.join(db_folder, "kg")
        try:
            with open(os.path.join(db_kg_folder, "RQ_Q_BM25.pkl"), "rb") as f:
                rq_t_data = pickle.load(f)
            with open(os.path.join(db_kg_folder, "DK_T_BM25.pkl"), "rb") as f:
                dk_l_data = pickle.load(f)

            rq_q_index = faiss.read_index(os.path.join(db_kg_folder, "RQ_Q_BERT.faiss"))
            dk_t_index = faiss.read_index(os.path.join(db_kg_folder, "DK_T_BERT.faiss"))

            with open(os.path.join(db_kg_folder, "RQ_Q_BERT.pkl"), "rb") as f:
                rq_q_values = pickle.load(f)
            with open(os.path.join(db_kg_folder, "DK_T_BERT.pkl"), "rb") as f:
                dk_t_values = pickle.load(f)

        except Exception as e:
            print(f"Error loading resources for {db_name}: {e}")
            return None

        _loaded_models[db_name] = {

            "RQ": {
                "bm25": rq_t_data['bm25_model'],
                "docs": rq_t_data['original_documents'],
                "faiss": rq_q_index,
                "vectors": rq_q_values
            },
            "DK": {
                "bm25": dk_l_data['bm25_model'],
                "docs": dk_l_data['original_documents'],
                "faiss": dk_t_index,
                "vectors": dk_t_values
            },
            "reranker": MONOBERT_MODEL,
            "bm25_tokenizer": BM25_TOKENIZER,
            "embedding_tokenizer": EMBEDDING_TOKENIZER,
            "embedding_model": EMBEDDING_MODEL,
            "device": DEVICE,
        }

    model_data = _loaded_models[db_name]

    def tokenize(text):
        return model_data["bm25_tokenizer"].tokenize(text)

    def single_kg_search(kg_type, query, top_k, rerank_k):
        # print(top_k)
        bm25 = model_data[kg_type]["bm25"]
        docs = model_data[kg_type]["docs"]
        faiss_index = model_data[kg_type]["faiss"]

        tokenized_query = tokenize(query)
        bm25_scores = np.array(bm25.get_scores(tokenized_query)).astype(np.float32)
        norm_bm25_scores = bm25_scores / (bm25_scores.sum() + 1e-8)

        # 嵌入向量
        with torch.no_grad():
            inputs = model_data["embedding_tokenizer"](query, return_tensors="pt", truncation=True, max_length=512).to(model_data["device"])
            outputs = model_data["embedding_model"](**inputs)
            query_embedding = outputs.last_hidden_state[:, 0, :].cpu().numpy().astype("float32")

        D, I = faiss_index.search(query_embedding, faiss_index.ntotal)
        embedding_scores = D[0]
        if isinstance(faiss_index, faiss.IndexFlatL2):
            embedding_scores = -embedding_scores

        norm_embedding_scores = (embedding_scores - np.min(embedding_scores)) / (
            np.max(embedding_scores) - np.min(embedding_scores) + 1e-8)

        # 综合分数
        combined_scores = 0.3 * norm_bm25_scores + 0.7 * norm_embedding_scores

        candidates = []
        seen = set()
        for idx in np.argsort(combined_scores)[::-1]:
            if docs[idx] not in seen:
                seen.add(docs[idx])
                candidates.append({
                    "text": docs[idx],
                    "score": combined_scores[idx]
                })
            if len(candidates) >= rerank_k:
                break
        # print()
        if model_data["reranker"] is None:
            final_docs = [_['text'] for _ in candidates[:top_k]]
            final_scores = [_['score'] for _ in candidates[:top_k]]
            return final_docs, final_scores

        reranked = model_data["reranker"].rerank(Query(query), [Text(c["text"]) for c in candidates])
        final_docs = [reranked[i].text for i in range(min(top_k, len(reranked)))]
        final_scores = [float(f"{reranked[i].score:f}") for i in range(min(top_k, len(reranked)))]

        return final_docs, final_scores

    def search_relevant_kg(query, top_k=5, rerank_k=15):
        QA_docs, QA_scores = single_kg_search("RQ", query, top_k, rerank_k)
        DK_docs, DK_scores = single_kg_search("DK", query, top_k, rerank_k)
        return QA_docs, QA_scores, DK_docs, DK_scores

    return search_relevant_kg

def add_relevant_kg(qa_list, db_ids,  data_root_folder):
    ###builing db knowledge searcher
    db_searcher = {}
    for db_id in db_ids:
        try:
            db_searcher[db_id] = filter_search_wrapper(db_id, data_root_folder)
        except Exception as e:
            print(f"Error loading resources for {db_id}: {e}")
            db_searcher[db_id] = None

    for qa in tqdm(qa_list, desc="Searching relevant KG", total=len(qa_list)):
        db_id = qa["db_id"]
        text = qa['text']
        searcher = db_searcher[db_id]
        QA_docs, QA_scores, DK_docs, DK_scores = searcher(text, top_k=15)
        qa['QA_docs'] = QA_docs
        qa['QA_scores'] = QA_scores
        # qa['QA_scores'] = QA_scores
        qa['DK_docs'] = DK_docs
        qa['DK_scores'] = DK_scores
        qa['relevant_kg'] = qa['QA_docs'][:5] + qa['DK_docs'][:5]
    return qa_list