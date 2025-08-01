import sys
import os
import yaml
import json
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils.db_utils import get_db_schema
import json
import re
import random
import sqlparse

from nltk.tokenize import word_tokenize
from nltk import ngrams
from sql_metadata import Parser

def extract_large_numbers(text):
    number_information = []
    patterns = {
        'thousand': 10 ** 3,
        'million': 10 ** 6,
        'billion': 10 ** 9,
        'trillion': 10 ** 12
    }

    for word, multiplier in patterns.items():
        matches = re.findall(r'(\d+\.?\d*)\s*{}'.format(word), text, flags=re.IGNORECASE)
        for match in matches:
            number = float(match) * multiplier
            number_information.append(match + " " + word + " = " + str(int(number)))

    for phrase, number in {'thousands of': 10 ** 3, 'millions of': 10 ** 6, 'billions of': 10 ** 9,
                           'trillions of': 10 ** 12}.items():
        if phrase in text:
            number_information.append(phrase + " = " + str(int(number)))

    large_number_evidence = ""
    for info in number_information:
        large_number_evidence += info + "; "

    return large_number_evidence.strip()


def remove_table_alias(s):
    try:
        tables_aliases = Parser(s).tables_aliases
    except Exception as e:
        return s

    new_tables_aliases = {}
    for i in range(1, 11):
        if "t{}".format(i) in tables_aliases.keys():
            new_tables_aliases["t{}".format(i)] = tables_aliases["t{}".format(i)]

    tables_aliases = new_tables_aliases
    for k, v in tables_aliases.items():
        # remove AS clauses
        s = s.replace("AS " + k + " ", "")
        # replace table alias with thier original names
        s = s.replace(k, v)

    return s


def remove_similar_comments(names, comments):
    '''
    Remove table (or column) comments that have a high degree of similarity with their names

    Arguments:
        names: a list of table (or column) names
        comments: a list of table (or column) comments

    Returns:
        new_comments: a list of new table (or column) comments
    '''
    new_comments = []
    for name, comment in zip(names, comments):
        if name.replace("_", "").replace(" ", "") == comment.replace("_", "").replace(" ", ""):
            new_comments.append("")
        else:
            new_comments.append(comment)

    return new_comments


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


def build_benckmark_schema(
        dataset_path,
        db_file_path,
        table_json_path
):
    '''
    Load spider-style dataset

    Arguments:
        dataset_path: directory to load the dataset from
        db_path: directory of databases (used for extracting schema, including tables, columns, column contents, and foreign keys)
        db_content_index_path: directory of database content sparse index
        source: source of examples
        table_json_path: directory to load additional database information (used for extracting comments for tables and columns)
        use_evidence: whether to use the additional evidence in the input sequence
    Returns:
        returned_dataset: prepared dataset
    '''
    returned_dataset = []

    dataset = json.load(open(dataset_path))
    additional_db_info = json.load(open(table_json_path))

    db_comments = dict()
    # record comments for tables and columns
    for db_info in additional_db_info:
        comment_dict = dict()

        column_names = [column_name.lower() for _, column_name in db_info["column_names_original"]]
        table_idx_of_each_column = [t_idx for t_idx, _ in db_info["column_names_original"]]
        column_comments = [column_comment.lower() for _, column_comment in db_info["column_names"]]

        assert len(column_names) == len(column_comments)
        column_comments = remove_similar_comments(column_names, column_comments)

        table_names = [table_name.lower() for table_name in db_info["table_names_original"]]
        table_comments = [table_comment.lower() for table_comment in db_info["table_names"]]

        assert len(table_names) == len(table_comments)
        table_comments = remove_similar_comments(table_names, table_comments)

        # enumerate each table and its columns
        for table_idx, (table_name, table_comment) in enumerate(zip(table_names, table_comments)):
            comment_dict[table_name] = {
                "table_comment": table_comment,
                "column_comments": dict()
            }
            for t_idx, column_name, column_comment in zip(table_idx_of_each_column, column_names, column_comments):
                # record columns in current table
                if t_idx == table_idx:
                    comment_dict[table_name]["column_comments"][column_name] = column_comment

        db_comments[db_info["db_id"]] = comment_dict

    db_id2schema = dict()

    for data in  dataset:
        db_id = data["db_id"]
        db_path = os.path.join(db_file_path, db_id, f"{db_id}.sqlite")
        if db_id in db_id2schema:
            continue
        else:
            db_id2schema[db_id] = {}
            db_id2schema[db_id]['schema'] = get_db_schema(db_path, db_comments, db_id)
            db_id2schema[db_id]['db_path'] = db_path
            print("Finish schema {}".format(db_id))
    return db_id2schema


if __name__ == "__main__":
    db_file_path = "./data/OmniSQL-datasets/data/Spider-DK/database"
    table_path = "./data/OmniSQL-datasets/data/Spider-DK/tables.json"
    data_path = "./data/OmniSQL-datasets/data/Spider-DK/Spider-DK.json"
    all_db_schema = build_benckmark_schema(data_path,db_file_path,table_path)
    db_schema_save_path = "./data/spider_DK_dev_schema.json"
    with open(db_schema_save_path, "w") as f:
        json.dump(all_db_schema, f, ensure_ascii=False, indent=4)
