import json
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))


import re
import random
import sqlparse
from tqdm import tqdm
from nltk.tokenize import word_tokenize
from nltk import ngrams
from sql_metadata import Parser
from pyserini.search.lucene import LuceneSearcher
from utils.bridge_content_encoder import get_matched_entries

def str_replace_ignore_case(evidence, schema_item_name):
    evidence = re.sub(re.escape(schema_item_name), schema_item_name, evidence, 0, re.IGNORECASE)

    return evidence

def obtain_n_grams(sequence, max_n):
    '''
    returns all grams of sequence less than or equal to `max_n`
    '''
    tokens = word_tokenize(sequence)
    all_grams = []
    for n in range(1, max_n + 1):
        all_grams.extend([" ".join(gram) for gram in ngrams(tokens, n)])

    return all_grams


def preprocess_evidence(evidence, schema_items):
    if evidence.strip() == "":
        return ""

    evidence = evidence.strip()
    # if evidence does not end with ";", add a ";" char
    if not evidence.endswith(";"):
        evidence += ";"

    # lowercase schema items appeared in the evidence
    for table in schema_items:
        if table["table_name"] in evidence.lower():
            evidence = str_replace_ignore_case(evidence, table["table_name"])

        for column_name in table["column_names"]:
            if column_name in evidence.lower():
                evidence = str_replace_ignore_case(evidence, column_name)

    evidence = evidence.replace("< =", "<=").replace("> =", ">=")

    return evidence

def match_db_content(qa_list, db_ids,
        schema_path,
        db_content_index_path,
        use_evidence,
      ):
    with open(schema_path, 'r') as f:
        all_db_schema = json.load(f)
    db_id2searcher = dict()
    for db_id in db_ids:
        db_id2searcher[db_id] = LuceneSearcher(os.path.join(db_content_index_path, db_id))

    for qa in tqdm(qa_list, total=len(qa_list), desc="Matching"):
        db_id = qa['db_id']
        question = qa['question']
        sql = qa['sql']
        db_schema = all_db_schema[db_id]
        if use_evidence:
            evidence = preprocess_evidence( qa['evidence'], db_schema['schema']['schema_items'])
        else:
            evidence = ""
        qa['text'] = f"{evidence};{question}"
        # coarse-grained matching between the input text and all contents in database
        grams = obtain_n_grams(qa['text'],  4)
        hits = []
        searcher = db_id2searcher[db_id]
        for query in grams:
            hits.extend(searcher.search(query, k=10))

        # hits = searcher.search(sample["text"], k = 50)

        coarse_matched_contents = dict()
        for i in range(len(hits)):
            docid = hits[i].docid  # 获取文档的 ID
            doc = searcher.doc(docid)  # 根据 ID 获取文档
            # print(doc.raw())  # 获取文档的原始内容
            matched_result = json.loads(doc.raw())
            # `tc_name` refers to column names like `table_name.column_name`, e.g., document_drafts.document_id
            tc_name = ".".join(matched_result["id"].split("-**-")[:2])
            if tc_name in coarse_matched_contents.keys():
                if matched_result["contents"] not in coarse_matched_contents[tc_name]:
                    coarse_matched_contents[tc_name].append(matched_result["contents"])
            else:
                coarse_matched_contents[tc_name] = [matched_result["contents"]]

        fine_matched_contents = dict()
        for tc_name, contents in coarse_matched_contents.items():
            # fine-grained matching between the question and coarse matched contents
            fm_contents = get_matched_entries(qa['text'], contents)

            if fm_contents is None:
                continue
            for _match_str, (field_value, _s_match_str, match_score, s_match_score, _match_size,) in fm_contents:
                if match_score < 0.9:
                    continue
                if tc_name in fine_matched_contents.keys():
                    if len(fine_matched_contents[tc_name]) < 25:
                        fine_matched_contents[tc_name].append(field_value.strip())
                else:
                    fine_matched_contents[tc_name] = [field_value.strip()]
        qa["matched_contents"] = fine_matched_contents

    return qa_list