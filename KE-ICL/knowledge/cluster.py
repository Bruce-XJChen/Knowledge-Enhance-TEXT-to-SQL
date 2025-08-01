import sys
import os
import yaml
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from model.models import call_llm, parse_to_json, add_history
from utils.db_schema import  build_full_schema_info, build_requested_schema_info
from utils.database import  get_table_row_counts,get_unique_column_values
from knowledge.prompt import *
import json
from utils.input_normalize import normalize_qa_pair
from tqdm import tqdm
### using TF-IDF Feature to classifiy the skeleton
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
import numpy as np
from sklearn.metrics import silhouette_score
from knowledge.skeleton import  *
# 读取 YAML 文件
with open('./knowledge/config.yaml', 'r', encoding='utf-8') as file:
    config = yaml.safe_load(file)

# 访问配置值
model_name = config['DEFAULT_LLM_MODEL_NAME']
api_key = config['DEFAULT_LLM_API_KEY']
api_base = config['DEFAULT_LLM_API_BASE']



def explain_schema_table(db_name, schema_info,  db_path, model_name,api_key, api_base):
    # Schema 表示形式(Name,Type, Description)
    db_schema = build_full_schema_info(schema_info)
    # print(db_schema)
    table_row_counts_list = []
    table_row_counts = get_table_row_counts(db_path)
    print("table_row_counts_list", table_row_counts_list)
    if table_row_counts:
        for table, count in table_row_counts.items():
            table_row_counts_list.append(f"Table {table} has {count} rows.")
    print("Table row counts:", table_row_counts)
    ### 数据库表数量
    table_row_counts_info = "\n".join(table_row_counts_list)
    messages = [
        {
            "role": "system",
            "content": [
                {
                    "type": "text",
                    "text": "You are a professional database engineer. You will use the following schema information to generate a database table description. Your Output must follow user request to output json format "
                }
            ]
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": TABLE_DESCIRPTIOBN_PROMPT.format(schema_info=db_schema,
                                                             table_row_counts=table_row_counts_info)
                }
            ]
        }
    ]
    # print(messages)
    response1 = call_llm(messages, model_name, api_key, api_base)
    # print("Response1: ", response1)
    db_table_json = parse_to_json(response1)
    # print("数据库表的描述信息：", db_table_json)
    table_comments = {}
    for table in db_table_json:
        table_comments[table["table_name"].lower()] = table["description"]

    messages = add_history(messages, str(db_table_json), BUSINESS_SCENARIOS_FOR_ONE_TABLE_REQUEST)

    ### 模型调用
    response2 = call_llm(messages, model_name, api_key, api_base)
    # print("LLM RESPONSE2", response2)
    one_table_json = parse_to_json(response2)
    # print("单表的业务场景描述：", one_table_json)

    messages = add_history(messages, str(one_table_json), BUSINESS_SCENARIOS_FOR_MULTIPLE_TABLES_REQUEST)
    # print(messages)
    response3 = call_llm(messages, model_name, api_key, api_base)
    # print("Respon1se3: ", response3)

    multiple_tables_json = parse_to_json(response3)

    # print("多表的业务场景描述：", multiple_tables_json)
    ###
    return table_comments, table_row_counts, one_table_json, multiple_tables_json


def scenario2knowledge(schema, table_comments, one_table_json, multiple_tables_json, model_name, api_key, api_base):
    question_list = {}
    for item in one_table_json:
        scenario = item["scenario"]
        tables = item["related_table"] if not isinstance(item["related_table"], str) else [item["related_table"]]
        data_interaction = item["data_interaction"]
        tables_schema_info = build_requested_schema_info(schema, tables, table_comments)
        query_generate_str = SCENARIO_EXAMPLE_GEN_PROMPT.format(
            scenario=f"{scenario},Possible data interaction: {data_interaction}", table_schema=tables_schema_info)
        messages = [
            {
                "role": "system",
                "content": [
                    {
                        "type": "text",
                        "text": "You are a professional database engineer. You will use the following schema information with its scenrio info to generate various query question. Your output must follow user request to output json format.Don't question user,just answer it. "
                    }
                ]
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": query_generate_str
                    }
                ]
            }
        ]

        # print(messages)
        response1 = call_llm(messages, model_name, api_key, api_base)

        scenario_questions = parse_to_json(response1)
        question_list[scenario] = scenario_questions

    for item in multiple_tables_json:
        scenario = item["scenario"]
        tables = item["related_tables"] if not isinstance(item["related_tables"], str) else [item["related_tables"]]
        data_interaction = item["data_interaction"]
        tables_schema_info = build_requested_schema_info(schema, tables, table_comments)
        query_generate_str = SCENARIO_EXAMPLE_GEN_PROMPT.format(
            scenario=f"{scenario},Possible data interaction: {data_interaction}", table_schema=tables_schema_info)
        messages = [
            {
                "role": "system",
                "content": [
                    {
                        "type": "text",
                        "text": "You are a professional database engineer. You will use the following schema information with its scenrio info to generate various query question. Your output must follow user request to output json format.Don't question user,just answer it. "
                    }
                ]
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": query_generate_str
                    }
                ]
            }
        ]
        #     print(messages)
        response1 = call_llm(messages, model_name, api_key, api_base)
        scenario_questions = parse_to_json(response1)
        question_list[scenario] = scenario_questions
    return question_list

def internal_qa_build(db_name, schema_path, db_path,  root_folder):

    all_schema_info = json.load(open(schema_path, "r"))
    db_schema = all_schema_info[db_name]['schema']
    db_folder = os.path.join(root_folder, db_name)
    if not os.path.exists(db_folder):
        os.mkdir(db_folder)
    db_kg_folder = os.path.join(db_folder, "kg")
    if not os.path.exists(db_kg_folder):
        os.mkdir(db_kg_folder)
    interal_qa_path = f"{db_kg_folder}/internal_question_list.json"
    if os.path.exists(interal_qa_path):
       return json.load(open(interal_qa_path, "r"))
    ### Model Internal Qa Exploration
    table_comments, table_row_counts, one_table_json, multiple_tables_json = explain_schema_table(db_name,
                                                                                                  db_schema,
                                                                                                  db_path,
                                                                                                  model_name,
                                                                                                  api_key,
                                                                                                  api_base)
    new_schema_info = []
    choosen_schema = all_schema_info[db_name]['schema']
    for table_info in choosen_schema['schema_items']:
        ### update table comment
        table_name = table_info['table_name'].lower()
        table_info['table_comment'] = table_comments[table_name] if table_name in table_comments else ''
        table_info['table_count'] = table_row_counts[table_name]
        ### update column_contents  if text should be to be 8 columns
        column_contents = table_info['column_contents']
        column_names = table_info['column_names']
        column_types = table_info['column_types']
        new_schema_info.append(table_info)
    all_schema_info[db_name]['schema']['schema_items'] = new_schema_info
    #### SAVE ALL_SCHEMA_INFO
    with open(schema_path, 'w') as f:
        json.dump(all_schema_info, f, indent=4)


    with open(f"{db_kg_folder}/table_comments.json", "w") as f:
        json.dump(table_comments, f, ensure_ascii=False, indent=4)

    with open(f"{db_kg_folder}/one_table_json.json", "w") as f:
        json.dump(one_table_json, f, ensure_ascii=False, indent=4)

    with open(f"{db_kg_folder}/multiple_tables_json.json", "w") as f:
        json.dump(multiple_tables_json, f, ensure_ascii=False, indent=4)

    print("Finish Generate Scenario")

    question_list = scenario2knowledge(db_schema, table_comments, one_table_json, multiple_tables_json,
                                       model_name,
                                       api_key,
                                       api_base)

    with open(f"{db_kg_folder}/internal_question_list.json", "w") as f:
        json.dump(question_list, f, ensure_ascii=False, indent=4)

    print("Finsh Generate Question List")

    return question_list


def sample_data_from_each_cluster(data, cluster_lables, sample_num):
    culster_data = [_ for _ in data if _['label'] == cluster_lables]
    if len(culster_data) < sample_num:
        return culster_data
    #### KMeans to cluster
    # 1. 加载数据
    sql_list = [item['skeleton2'] for item in culster_data]  # 预处理函数需自定义

    # 2. 构建 TF-IDF 矩阵
    vectorizer = TfidfVectorizer(lowercase=False, token_pattern=r'\b\w+\b', min_df=2)
    tfidf_matrix = vectorizer.fit_transform(sql_list)
    print(tfidf_matrix.shape)
    # 3. 构建 KMeans 模型
    sample_num = min(sample_num, len(culster_data))
    kmeans = KMeans(n_clusters=sample_num, random_state=42)
    kmeans.fit(tfidf_matrix)
    # 4. 获取每个簇的样本
    sample_data = []
    cluster_labels = kmeans.labels_
    unique_labels = np.unique(cluster_labels)
    # 5. 记录每个标本的所在类的数据量
    for label in unique_labels:
        # 获取当前聚类的索引
        cluster_indices = np.where(cluster_labels == label)[0]

        # 检查聚类是否为空
        if len(cluster_indices) == 0:
            print(f"Warning: Cluster {label} is empty. Skipping...")
            continue

        # 确定实际采样数量（不超过聚类大小）
        actual_sample_size = min(sample_num, len(cluster_indices))

        # 从聚类中随机采样
        sample_indices = np.random.choice(cluster_indices, actual_sample_size, replace=False)
        sample_data.extend([culster_data[i] for i in sample_indices])

    return sample_data



def find_representive_sqls_in_querise(db_data, db_name, schema_path, root_folder ):
    all_schema_info = json.load(open(schema_path, "r"))
    db_schema = all_schema_info[db_name]['schema']
    db_folder = os.path.join(root_folder, db_name)
    if not os.path.exists(db_folder):
        os.mkdir(db_folder)
    db_kg_folder = os.path.join(db_folder, "kg")
    if not os.path.exists(db_kg_folder):
        os.mkdir(db_kg_folder)
    #### skeleton extraction
    for data in tqdm(db_data, total=len(db_data), desc="Processing query2skeleton"):
        db_schema = all_schema_info[db_name]
        try:
            skeleton1, skeleton2, skeleton3 = build_diff_skeleton(data['sql'], db_schema)
        except Exception as e:
            skeleton1,skeleton2,skeleton3 = data['sql'], data['sql'], data['sql']
        data['skeleton1'] = skeleton1
        data['skeleton2'] = skeleton2
        data['skeleton3'] = skeleton3

    sql_list = [item['skeleton1'] for item in db_data]  # 预处理函数需自定义
    # 2. 构建 TF-IDF 矩阵
    vectorizer = TfidfVectorizer(lowercase=False, token_pattern=r'\b\w+\b', min_df=2)
    tfidf_matrix = vectorizer.fit_transform(sql_list)


    ####best_k cluster
    silhouette_scores = []
    k_range = range(6, 30)  # 测试 K=2 到 K=20
    for k in k_range:
        kmeans = KMeans(n_clusters=k, random_state=42)
        labels = kmeans.fit_predict(tfidf_matrix)
        score = silhouette_score(tfidf_matrix, labels)
        silhouette_scores.append(score)
    # 找出得分最高的 k 值

    best_k_index = silhouette_scores.index(max(silhouette_scores))

    best_k = k_range[best_k_index]
    print("Best K: ", best_k)
    kmeans = KMeans(n_clusters=best_k, random_state=42)
    labels = kmeans.fit_predict(tfidf_matrix)
    for data_item, label in zip(db_data, labels):
        data_item['label'] = int(label)

    ### building sample data
    db_sample_data = []
    for cluster_label in range(best_k):
        sample_data = sample_data_from_each_cluster(db_data, cluster_label, 5)
        db_sample_data.extend(sample_data)
    sample_data_save_path = os.path.join(db_kg_folder, "representive_sql.json")
    with open(sample_data_save_path, 'w') as f:
        json.dump(db_sample_data, f, indent=4)


if __name__ == "__main__":
    root_folder = "./data"
    schema_path = "/public/qth/data/OmniSQL-datasets/data/EHRSQL/schema.json"
    db_name = "eicu"

    db_folder = os.path.join(root_folder, db_name)
    if not os.path.exists(db_folder):
        os.mkdir(db_folder)
    db_kg_folder = os.path.join(db_folder, "kg")
    if not os.path.exists(db_kg_folder):
        os.mkdir(db_kg_folder)
    syn_scene_qa_path = os.path.join(db_kg_folder, "internal_question_list.json")
    db_path = "/public/qth/data/OmniSQL-datasets/data/EHRSQL/database/eicu/eicu.sqlite"


    ###judge interal_kg exist
    if not os.path.exists(syn_scene_qa_path):
        scene_questions = internal_qa_build(db_name, schema_path, db_path, root_folder)
    else:
        with open(syn_scene_qa_path, 'r', encoding='utf-8') as file:
            scene_questions = json.load(file)
    questions_list = []
    for scene, qa_list in scene_questions.items():
        questions_list.extend(qa_list)
    questions_list = normalize_qa_pair(questions_list)
    print("Number of questions: ", len(questions_list))
    ### judge representive sql exist
    sample_data_save_path = os.path.join(db_kg_folder, "representive_sql.json")
    if not os.path.exists(sample_data_save_path):
        find_representive_sqls_in_querise(questions_list, db_name, schema_path, root_folder)

























