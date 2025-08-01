import json
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))


from model.models import call_llm, parse_to_json, add_history,call_llm_concurrent
import os

os.environ["TOKENIZERS_PARALLELISM"] = "true"
from transformers import AutoTokenizer, AutoModel
from model.embedding import get_query_embedding
import torch
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from tqdm import tqdm
import pickle
import faiss
from rerank.base import Query, Text
from rerank.transformer import MonoBERT
from utils.db_schema import *
from utils.sqlite import KEYWORD_COLUMN_TYPE
from utils.database import  excute_sql_parrallel
from synthetic.prompt import *
import yaml


# 读取 YAML 文件
with open('./synthetic/config.yaml', 'r', encoding='utf-8') as file:
    config = yaml.safe_load(file)

# 访问配置值
model_name = config['DEFAULT_LLM_MODEL_NAME']
api_key = config['DEFAULT_LLM_API_KEY']
api_base = config['DEFAULT_LLM_API_BASE']

def filter_search_wrapper(db_name, root_folder):
    db_folder = os.path.join(root_folder, db_name)
    if not os.path.exists(db_folder):
        os.mkdir(db_folder)
    db_kg_folder = os.path.join(db_folder, "kg")

    # Load BM25
    db_bm25_file = os.path.join(db_kg_folder, "bm25_model.pkl")
    with open(db_bm25_file, "rb") as f:
        db_bm25_data = pickle.load(f)

    # Load FAISS index
    faiss_file = os.path.join(db_kg_folder, "faiss_index.faiss")
    faiss_index = faiss.read_index(faiss_file)

    # Load KG values (语料)
    with open(os.path.join(db_kg_folder, "kg_values.pkl"), "rb") as f:
        kg_values = pickle.load(f)  # List[str] 与向量顺序一一对应

    # Load rerank model
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    monobert = MonoBERT.get_model("/public/model/monobert-large-msmarco", device=device)
    mono_tokenizer = MonoBERT.get_tokenizer("/public/model/bert-large-uncased")
    rerank_model = MonoBERT(monobert, mono_tokenizer)

    # Load tokenizer for BM25
    deepseek_tokenizer = AutoTokenizer.from_pretrained("/public/qth/models/Qwen2.5-Coder-7B-Instruct")



    def tokenize(text):
        return deepseek_tokenizer.tokenize(text)

    embedding_model_path = "/public/qth/models/bert-base-uncased"

    ### load BETR MODEL
    embedding_tokenizer = AutoTokenizer.from_pretrained(embedding_model_path)
    embedding_model = AutoModel.from_pretrained(embedding_model_path)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    embedding_model.to(device)

    def search_relevant_kg(query, top_k=5, rerank_k=5):
        # --- BM25 score ---
        bm25 = db_bm25_data['bm25_model']
        tokenized_query = tokenize(query)
        bm25_scores = np.array(bm25.get_scores(tokenized_query))
        bm25_scores = bm25_scores.astype(np.float32)
        norm_bm25_scores = bm25_scores / (bm25_scores.sum() + 1e-8)

        # --- FAISS Semantic Score ---
        # Get query embedding
        with torch.no_grad():
            inputs = embedding_tokenizer(query, return_tensors="pt", truncation=True, max_length=512).to(device)
            outputs = embedding_model(**inputs)
            query_embedding = outputs.last_hidden_state[:, 0, :]  # [CLS]
            query_embedding = query_embedding.cpu().numpy().astype("float32")

        D, I = faiss_index.search(query_embedding, faiss_index.ntotal)  # shape: (1, N)
        embedding_scores = D[0]  # similarity or distance

        # If using L2 index, transform to similarity
        if isinstance(faiss_index, faiss.IndexFlatL2):
            embedding_scores = -embedding_scores  # 距离越小 -> 相似度越大

        norm_embedding_scores = (embedding_scores - np.min(embedding_scores)) / (np.max(embedding_scores) - np.min(embedding_scores) + 1e-8)

        # --- 合并打分 ---
        combined_scores = 0.3 * norm_bm25_scores + norm_embedding_scores

        # --- 选出前 rerank_k ---
        sorted_indices = np.argsort(combined_scores)[::-1]
        top_rerank_k_indices = sorted_indices[:rerank_k]
        top_rerank_k_documents = [kg_values[i] for i in top_rerank_k_indices]

        # 去重
        top_rerank_k_documents = list(dict.fromkeys(top_rerank_k_documents))
        ###
        if rerank_k <= top_k:
            return top_rerank_k_documents, combined_scores[top_rerank_k_indices].tolist()
        # --- MonoBERT 重排 ---
        query_obj = Query(query)
        texts = [Text(doc) for doc in top_rerank_k_documents]
        reranked = rerank_model.rerank(query_obj, texts)

        # --- 选出最终 top_k ---
        reranked_docs, scores = [], []
        for i in range(min(top_k, len(reranked))):
            reranked_docs.append(reranked[i].text)
            scores.append(float(f"{reranked[i].score:f}"))

        return reranked_docs, scores

    return search_relevant_kg





### filter search_relevant knowledge


def search_need_datatype_based_on_sql_template(sql_template):
    need_column_types = []
    for keyword, column_type in  KEYWORD_COLUMN_TYPE.items():
        if keyword.lower() in sql_template.lower():
            need_column_types.extend(column_type)
    return list(set(need_column_types))



def generate_qa_pairs(db_name, schema_path , db_path, root_folder, goal_template_file= "sampled_templates.json", scored_qa_file="qa_list_judged.json"):
    all_schema_info = json.load(open(schema_path, "r"))
    db_schema = all_schema_info[db_name]['schema']
    db_folder = os.path.join(root_folder, db_name)
    if not os.path.exists(db_folder):
        os.mkdir(db_folder)
    db_syn_folder = os.path.join(db_folder, "syn")
    if not os.path.exists(db_syn_folder):
        os.mkdir(db_syn_folder)
    db_table_names = [table_info['table_name'] for table_info in db_schema['schema_items']]
    print(db_table_names)
    ###
    goal_template_path = os.path.join(db_syn_folder, goal_template_file)
    with open(goal_template_path, "r") as f:
        goal_templates = json.load(f)
    gen_data_path = os.path.join(db_syn_folder, f"qa_list.json")
    scored_qa_path = os.path.join(db_syn_folder, scored_qa_file)
    high_scored_qa_path = os.path.join(db_syn_folder, "high_scored_qa_list.json")
    searcher = filter_search_wrapper(db_name, root_folder)
    if not os.path.exists(gen_data_path):
        print("-------------SELECT TABLES-------------")
        messages = []
        print("Goal template Length: ", len(goal_templates))
        for tmp in tqdm(goal_templates, total=len(goal_templates), desc="Search Relevant Knowledge"):
            ### Select Tables
            table_prompt = build_cls_tables_info(copy.deepcopy(all_schema_info[db_name]['schema']), shuffle=True)
            ### Terms information
            relevant_kg, scores = searcher(tmp)
            terms_info_str = "\n".join(relevant_kg)
            input_dict = {
                "schema_info": table_prompt,
                "terms_info": terms_info_str,
                "sql_template": tmp
            }
            messages.append(TABLE_SELECT_PROMPT.format(**input_dict))
        responses = call_llm_concurrent(messages, model_name, api_key, api_base)
        print("-------------SQL GENERATION-------------")
        messages2 = []
        used_kg = []
        used_schema = []
        fine_response_index = []
        for i, (response, tmp) in enumerate(zip(responses, goal_templates)):
            try:
                json_data = parse_to_json(response)
                select_table = json_data['required_tables']
                reason = json_data['reason']
                need_datatype = search_need_datatype_based_on_sql_template(tmp)
                filtered_schema = rebuild_schema(copy.deepcopy(db_schema), select_table, reason, need_datatype, 10)
                filtered_schema_info = build_full_schema_info(copy.deepcopy(filtered_schema), need_column_content=True,
                                                              shuffle=True)
                simple_schema_str = []
                for table_info in filtered_schema['schema_items']:
                    table_name = table_info['table_name']
                    column_names = table_info['column_names']
                    column_names_str = "|".join(column_names)
                    simple_schema_str.append(f"-Table: {table_name} -Column: {column_names_str}")
                simple_schema_str = "\n".join(simple_schema_str)
                search_str = f"Fill SQL Template: {tmp} though {simple_schema_str}\n "
                relevant_kg, scores = searcher(search_str)
                table_terms = "\n".join(relevant_kg)
                input_dict = {
                    "schema_info": filtered_schema_info,
                    "term_info": table_terms,
                    "sql_template": tmp
                }
                used_schema.append(filtered_schema)
                used_kg.append(relevant_kg)
                messages2.append(SQL_GEN_PROMPT.format(**input_dict))
                fine_response_index.append(i)
            except Exception as e:
                print(e)
                continue
        ### ReWrite Index
        goal_templates = [goal_templates[i] for i in fine_response_index]
        assert len(goal_templates) == len(messages2)
        print("---------SQL Gen---------")
        responses2 = call_llm_concurrent(messages2, model_name, api_key, api_base)

        print("---------Check SQL Correctness---------")
        sqls = []
        sql_map_list = []
        fine_response_index = []
        for i, response in enumerate(responses2):
            try:
                json_data = parse_to_json(response)
                sql = json_data["generated_sql"]
                sqls.append(sql)
                sql_map = json_data['resolution_map']
                sql_map_list.append(sql_map)
                fine_response_index.append(i)
            except Exception as e:
                print(e)
                continue
        ### ReWrite Index
        goal_templates = [goal_templates[i] for i in fine_response_index]
        used_schema = [used_schema[i] for i in fine_response_index]
        used_kg = [used_kg[i] for i in fine_response_index]
        assert len(goal_templates) == len(sqls)
        ### Execute SQL
        sql_results = []
        total_tasks = len(sqls)
        batch_size = 50
        for i in range(0, total_tasks, batch_size):
            # 防止越界
            print("Batch", i // batch_size + 1)
            batch_sqls = sqls[i:min(i + batch_size, total_tasks)]
            batch_sql_results = excute_sql_parrallel(db_path, batch_sqls)
            sql_results.extend(batch_sql_results)
        print("---------Check SQL Correctness---------")
        right_index = [i for i, result in enumerate(sql_results) if "sql execute fail" not in result[1]]
        print("---------Question Generation---------")
        message3 = []
        for i in right_index:
            tmp = goal_templates[i]
            sql = sqls[i]
            sql_result = sql_results[i]
            kg = used_kg[i]
            schema = used_schema[i]
            sql_map = sql_map_list[i]
            #### question generation
            schema_info_str = build_full_schema_info(copy.deepcopy(schema), need_column_content=True, shuffle=True)
            table_terms = "\n".join(kg)
            input_dict = {
                "schema": schema_info_str,
                "terms": table_terms,
                "sql": sql
            }
            message3.append(QUESTION_GEN_PROMPT.format(**input_dict))
        responses3 = call_llm_concurrent(message3, model_name, api_key, api_base)

        filtered_templates = [goal_templates[i] for i in right_index]
        filtered_schemas = [used_schema[i] for i in right_index]
        filtered_kgs = [used_kg[i] for i in right_index]
        filtered_sqls = [sqls[i] for i in right_index]
        filtered_sql_maps = [sql_map_list[i] for i in right_index]
        filtered_sql_results = [sql_results[i] for i in right_index]

        gen_qa_list = []

        for i in range(len(right_index)):
            try:
                tmp = filtered_templates[i]
                schema = filtered_schemas[i]
                kg = filtered_kgs[i]
                sql = filtered_sqls[i]
                sql_map = filtered_sql_maps[i]
                sql_result = filtered_sql_results[i][1][:min(len(filtered_sql_results[i][1]), 500)]
                response = responses3[i]
                question_info_list = parse_to_json(response)
                for item in question_info_list:
                    for q in item['questions']:
                        gen_qa_list.append({"db_name": db_name, "template": tmp, "schema": schema, "terms_kg": kg,
                                            "sql_map": sql_map, "sql_res": sql_result, "question": q, "sql": sql })
            except Exception as e:
                print(e)
        with open(gen_data_path, "w") as f:
            json.dump(gen_qa_list, f, indent=4)

        with open(gen_data_path, "r") as f:
            gen_qa_list = json.load(f)
        print(len(gen_qa_list))
        print("---------Question-SQL Check---------")
        messages4 = []
        for item in gen_qa_list:
            ######
            q = item['question']
            sql = item['sql']
            sql_res = item['sql_res']
            kg = item['terms_kg']
            schema = item['schema']
            schema_info = build_full_schema_info(copy.deepcopy(schema), need_column_content=True)
            terms_info = "\n".join(kg)
            input_dict = {
                "schema_info": schema_info,
                "terminology_info": terms_info,
                "question": q,
                "sql_query": sql,
                "execution_result": sql_res
            }
            messages4.append(JUDGE_ALIGNMENT_PROMPTV2.format(**input_dict))
        print("---------Question-SQL Check---------")
        responses5 = call_llm_concurrent(messages4, model_name, api_key, api_base)
        for gen_sq, response in zip(gen_qa_list, responses5):
            try:
                json_data = parse_to_json(response)
                gen_sq['gpt_score'] = json_data['score']
                gen_sq['gpt_feedback'] = json_data['feedback']
            except:
                gen_sq['gpt_score'] = 0
                gen_sq['gpt_feedback'] = ''
        # responses6 = call_llm_concurrent(messages4, 'gemini-1.5-flash-latest', LLM_API_KEY, LLM_API_BASE)
        for gen_sq, response in zip(gen_qa_list, responses5):
            try:
                json_data = parse_to_json(response)
                gen_sq['gemini_score'] = json_data['score']
                gen_sq['gemini_feedback'] = json_data['feedback']
            except:
                gen_sq['gemini_score'] = 0
                gen_sq['gemini_feedback'] = ''
        ### Average Score
        for gen_sq in gen_qa_list:
            gen_sq['score'] = (gen_sq['gpt_score'] + gen_sq['gemini_score']) / 2
        ### Average Score
        avg_score = sum([item['score'] for item in gen_qa_list]) / len(gen_qa_list)
        ### High Score Num sorce >= 8
        high_score_num = len([item for item in gen_qa_list if item['score'] >= 8])

        print(f"Average Score: {avg_score}")
        print(f"High Score Num sorce >= 8: {high_score_num}")
        with open(scored_qa_path, "w") as f:
            json.dump(gen_qa_list, f, indent=4)

        with open(high_scored_qa_path, "w") as f:
            json.dump([item for item in gen_qa_list if item['score'] >= 8], f, indent=4)



if __name__ == "__main__":

    root_folder = "./data"
    schema_path = "/public/qth/data/OmniSQL-datasets/data/EHRSQL/schema.json"
    db_name = "eicu"
    db_path = "/public/qth/data/OmniSQL-datasets/data/EHRSQL/database/eicu/eicu.sqlite"
    generate_qa_pairs(db_name, schema_path, db_path, root_folder)



