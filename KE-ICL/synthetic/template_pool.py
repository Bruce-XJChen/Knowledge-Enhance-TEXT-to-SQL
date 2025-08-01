import json
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import sqlglot
from sqlglot import expressions, tokens
from tqdm import tqdm
### using TF-IDF Feature to classifiy the skeleton
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sqlglot import parse_one
from sqlglot.optimizer import optimize
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from utils.sqlite import *
import random
from utils.sqlite import  extract_sqlite_keywords, sqlite_keywords
def sample_template_from_pool(db_name, root_folder, alpha=10, sample_num=1500):
    db_folder = os.path.join(root_folder, db_name)
    if not os.path.exists(db_folder):
        os.mkdir(db_folder)
    db_kg_folder = os.path.join(db_folder, "kg")

    db_syn_folder = os.path.join(db_folder, "syn")
    if not os.path.exists(db_syn_folder):
        os.mkdir(db_syn_folder)

    # Load the templates
    template_pool_file = "./pool/templates_dict.json"
    with open(template_pool_file, "r") as f:
        templates_dict = json.load(f)
    all_tmps = []
    for level, templates in templates_dict.items():
        all_tmps.extend(templates)

    # Load representative SQLs
    representive_sql_save_path = os.path.join(db_kg_folder, "representive_sql.json")
    with open(representive_sql_save_path, "r") as f:
        representive_sqls = json.load(f)
    db_sample_tmps = [_['skeleton2'] for _ in representive_sqls]

    # Compute TF-IDF
    vectorizer = TfidfVectorizer(lowercase=False, token_pattern=r'\b\w+\b', min_df=2)
    db_sample_tfidf = vectorizer.fit_transform(db_sample_tmps)
    all_tmps_tfidf = vectorizer.transform(all_tmps)

    # Cosine similarity
    similarity_matrix = cosine_similarity(all_tmps_tfidf, db_sample_tfidf)
    average_similarities = similarity_matrix.mean(axis=1)  # shape = [len(all_tmps)]

    # Map similarities to sampling probabilities
    eps = 1e-8  # to avoid 0^alpha
    weights = (average_similarities + eps) ** alpha
    probabilities = weights / weights.sum()

    # Sample without replacement
    sample_num = min(sample_num, len(all_tmps))  # avoid over-sampling
    sampled_indices = np.random.choice(len(all_tmps), size=sample_num, replace=False, p=probabilities)
    sampled_templates = [all_tmps[i] for i in sampled_indices]

    ###save sampled templates to syn folder
    sampled_templates_save_path = os.path.join(db_syn_folder, "sampled_templates.json")
    with open(sampled_templates_save_path, "w") as f:
        json.dump(sampled_templates, f, ensure_ascii=False, indent=4)


def sample_templates(db_name, root_folder, alpha=10, sample_num=1500):
    db_folder = os.path.join(root_folder, db_name)
    if not os.path.exists(db_folder):
        os.mkdir(db_folder)
    db_kg_folder = os.path.join(db_folder, "kg")

    db_syn_folder = os.path.join(db_folder, "syn")
    if not os.path.exists(db_syn_folder):
        os.mkdir(db_syn_folder)

    # Load the templates
    template_pool_file = "./pool/templates_dict.json"
    with open(template_pool_file, "r") as f:
        templates_dict = json.load(f)
    all_tmps = []
    for level, templates in templates_dict.items():
        all_tmps.extend(templates)

    # Load representative SQLs
    representive_sql_save_path = os.path.join(db_kg_folder, "representive_sql.json")
    with open(representive_sql_save_path, "r") as f:
        representive_sqls = json.load(f)
    db_sample_tmps = [ _['skeleton2'] for _ in representive_sqls]

    # Compute TF-IDF
    vectorizer = TfidfVectorizer(lowercase=False, token_pattern=r'\b\w+\b', min_df=2)
    db_sample_tfidf = vectorizer.fit_transform(db_sample_tmps)
    all_tmps_tfidf = vectorizer.transform(all_tmps)

    # Cosine similarity
    similarity_matrix = cosine_similarity(all_tmps_tfidf, db_sample_tfidf)
    average_similarities = similarity_matrix.mean(axis=1)  # shape = [len(all_tmps)]

    # Map similarities to sampling probabilities
    eps = 1e-8  # to avoid 0^alpha
    weights = (average_similarities + eps) ** alpha
    probabilities = weights / weights.sum()

    # Sample without replacement
    sample_num = min(sample_num, len(all_tmps))  # avoid over-sampling
    sampled_indices = np.random.choice(len(all_tmps), size=sample_num, replace=False, p=probabilities)
    sampled_templates = [ extract_sqlite_keywords(all_tmps[i], sqlite_keywords) for i in sampled_indices]
    sampled_probs = probabilities[sampled_indices]
    sampled_probs /= sampled_probs.sum()  # 再次归一化

    return sampled_templates, sampled_probs.tolist()  #返回模板和对应的概率




def sample_templates_from_exisited_pool(db_name, root_folder,exisiting_qa_tmps,alpha=10, sample_num=1500, rate=1):
    db_folder = os.path.join(root_folder, db_name)
    if not os.path.exists(db_folder):
        os.mkdir(db_folder)
    db_kg_folder = os.path.join(db_folder, "kg")

    db_syn_folder = os.path.join(db_folder, "syn")
    if not os.path.exists(db_syn_folder):
        os.mkdir(db_syn_folder)

    # # Load the templates
    # template_pool_file = "./pool/templates_dict.json"
    # with open(template_pool_file, "r") as f:
    #     templates_dict = json.load(f)
    # all_tmps = []
    # for level, templates in templates_dict.items():
    #     all_tmps.extend(templates)

    # Load representative SQLs
    representive_sql_save_path = os.path.join(db_kg_folder, "representive_sql.json")
    with open(representive_sql_save_path, "r") as f:
        representive_sqls = json.load(f)
    ### 随机抽取 rate % representive
    random_rq_num = int(len(representive_sqls) * rate)
    # print(representive_sqls[:2])
    random.shuffle(representive_sqls)
    representive_sqls = representive_sqls[:random_rq_num]
    print("representive sql length", len(representive_sqls))
    representive_sql_tmps = [extract_sqlite_keywords(_['sql'], sqlite_keywords) for _ in representive_sqls]
    representive_sql_tmps= list(set(representive_sql_tmps))
    #### load existing qa_tmps
    # Compute TF-IDF
    vectorizer = TfidfVectorizer(lowercase=False, token_pattern=r'\b\w+\b', min_df=2)
    db_sample_tfidf = vectorizer.fit_transform(representive_sql_tmps)
    all_tmps_tfidf = vectorizer.transform(exisiting_qa_tmps)

    # Cosine similarity
    similarity_matrix = cosine_similarity(all_tmps_tfidf, db_sample_tfidf)
    average_similarities = similarity_matrix.mean(axis=1)  # shape = [len(all_tmps)]

    # Map similarities to sampling probabilities
    eps = 1 if alpha <0 else 1e-8
    weights = (average_similarities + eps) ** alpha
    probabilities = weights / weights.sum()

    # Sample without replacement
    sample_num = min(sample_num, len(exisiting_qa_tmps))  # avoid over-sampling
    sampled_indices = np.random.choice(len(exisiting_qa_tmps), size=sample_num, replace=False, p=probabilities)
    sampled_templates = [exisiting_qa_tmps[i] for i in sampled_indices]
    sampled_probs = probabilities[sampled_indices]
    sampled_probs /= sampled_probs.sum()  # 再次归一化

    return sampled_templates, sampled_probs.tolist()  # 返回模板和对应的概率


if __name__ == "__main__":
    root_folder = "./data"
    schema_path = "/public/qth/data/OmniSQL-datasets/data/EHRSQL/schema.json"
    db_name = "eicu"
    # explain_table_and_column(db_name, schema_path, root_folder)
    sample_template_from_pool(db_name, root_folder, alpha=10, sample_num=3500)








