import random
import re
import sqlglot
import sqlite3
import pandas as pd
from func_timeout import func_set_timeout, FunctionTimedOut
import concurrent.futures
from tqdm import tqdm
import multiprocessing
import time
import signal
import psutil
import os
import copy
class TimeoutError(Exception):
    pass

def handler(signum, frame):
    raise TimeoutError("SQL execution timed out")



def detect_special_char(name):
    for special_char in ['(', '-', ')', ' ', '/']:
        if special_char in name:
            return True

    return False

def add_quotation_mark(s):
    return "`" + s + "`"


def clean_comment(s):
    s = s.strip()
    s = s.replace("\n", " ").replace("\t", " ")
    while "  " in s :
        s = s.replace("  ", " ")
    return s


def remove_quote(text: str) -> str:
    """
    If the text is wrapped by a pair of quote symbols, remove them.
    In the middle of the text, the same quote symbol should remove the '/' escape character.
    """
    for quote in ['"', "'", "`", "*"]:
        while text.startswith(quote) and text.endswith(quote):
            text = text[1:-1]
            text = text.replace(f"\\{quote}", quote)
    return text.strip()




def build_full_schema_info(schema, need_column_desc=True, need_foreign_key=True, need_column_content=False, need_pk_indicator=False, shuffle=False ):
    schema_info = ""
    table_format = "- Table : {table_name}\n Table description: {table_comment}\n Table data length: {table_nums}\n {columns_info}\n\n"
    shcema_items = copy.deepcopy(schema['schema_items'])
    if shuffle:
        ### Reset random seed
        random.seed(0)
        random.shuffle(shcema_items)
    for table in shcema_items[::-1]:
        table_name, table_comment, table_nums = table['table_name'], table['table_comment'], table.get('table_num', "")
        if detect_special_char(table_name):
            table_name = add_quotation_mark(table_name)

        column_info_list = []
        for column_name, column_type, column_comment, column_content, pk_indicator in \
                zip(table["column_names"], table["column_types"], table["column_comments"],
                    table["column_contents"], table["pk_indicators"]):
            if detect_special_char(column_name):
                column_name = add_quotation_mark(column_name)
            additional_column_info = []
            # column type
            additional_column_info.append(column_type)
            # column comment
            if column_comment != "" and need_column_desc:
                additional_column_info.append(clean_comment(column_comment))
            # representive column values
            if len(column_content) != 0 and need_column_content:
                if None in column_content:
                    column_content.remove(None)
                if len(column_content) > 3:
                    ### randomly sample 3 values
                    random.seed(time.time())
                    tmp_column_content = random.sample(column_content, 2)
                    tmp_column_content = [ x for x in tmp_column_content if len(str(x)) < 20]
                    additional_column_info.append("(" + " , ".join(tmp_column_content) + ")")
                else:
                    tmp_column_content = [x for x in column_content if len(str(x)) < 20]
                    additional_column_info.append("(" + " , ".join(tmp_column_content) + ")")
            # pk indicator
            if pk_indicator != 0 and need_pk_indicator:
                additional_column_info.append("PRIMARY_KEY")

            column_info_list.append(
                "   - Column: " + column_name + "(" + ",".join(additional_column_info) + ")")
        if shuffle:
            random.shuffle(column_info_list)
        schema_info += table_format.format(table_name = table_name, table_comment=table_comment, table_nums = table_nums, columns_info = "\n".join(column_info_list))
    if len(schema["foreign_keys"]) != 0:
        schema_info += "- FOREIGN KEYS:\n"
        for foreign_key in schema["foreign_keys"]:
            for i in range(len(foreign_key)):
                if detect_special_char(foreign_key[i]):
                    foreign_key[i] = add_quotation_mark(foreign_key[i])
            schema_info += "# {}.{} = {}.{}\n".format(foreign_key[0], foreign_key[1], foreign_key[2],
                                                        foreign_key[3])
    else:
        schema_info += "- FOREIGN KEYS: None\n"
    return schema_info



def build_requested_schema_info(schema, tables, shuffle = True):
    schema_info = ""
    table_format = "- Table{table_comment}: {table_name}\n{columns_info}\n\n"

    for table in schema['schema_items'][::-1]:
        table_name = table['table_name']
        if table_name not in tables:
            continue
        table_comment = table['table_comment']
        if detect_special_char(table_name):
            table_name = add_quotation_mark(table_name)
        column_info_list = []
        for column_name, column_type, column_comment, column_content, pk_indicator in \
                zip(table["column_names"], table["column_types"], table["column_comments"],
                    table["column_contents"], table["pk_indicators"]):
            if detect_special_char(column_name):
                column_name = add_quotation_mark(column_name)
            additional_column_info = []
            # column type
            additional_column_info.append(column_type)
            # column comment
            if column_comment != "":
                additional_column_info.append(clean_comment(column_comment))
            # representive column values
            if len(column_content) != 0:
                if None in column_content:
                    column_content.remove(None)
                if len(column_content) > 3:
                    ### randomly sample 3 values
                    tmp_column_content = random.sample(column_content, 3)
                    additional_column_info.append("(" + " , ".join(tmp_column_content) + ")")
                else:
                    additional_column_info.append("(" + " , ".join(column_content) + ")")

            # pk indicator
            if pk_indicator != 0:
                additional_column_info.append("PRIMARY_KEY")

            column_info_list.append(
                "   - Column: " + column_name + "(" + ",".join(additional_column_info) + ")")
        if shuffle:
            random.shuffle(column_info_list)
        schema_info += table_format.format(table_comment= table_comment ,table_name = table_name, columns_info = "\n".join(column_info_list))
    if len(schema["foreign_keys"]) != 0:
        schema_info += "- FOREIGN KEYS:\n"
        for foreign_key in schema["foreign_keys"]:
            for i in range(len(foreign_key)):
                if detect_special_char(foreign_key[i]):
                    foreign_key[i] = add_quotation_mark(foreign_key[i])
            if foreign_key[0] in tables and foreign_key[2] in tables:
                schema_info += "# {}.{} = {}.{}\n".format(foreign_key[0], foreign_key[1], foreign_key[2],
                                                        foreign_key[3])
    else:
        schema_info += "- FOREIGN KEYS: None\n"
    return schema_info


def build_cls_tables_info(schema, shuffle = False):
    ### Table classication info conain table name , table comment , table nums, coloumn types info of table  foreign key
    table_info_list = []
    for table_info in schema['schema_items']:
        table_name = table_info['table_name']
        table_comment = table_info['table_comment']
        table_num = table_info['table_count']
        ###statistic column type
        column_types = {}
        for column_type in table_info['column_types']:
            if column_type not in column_types:
                column_types[column_type] = 1
            else:
                column_types[column_type] += 1
        ### be a str
        table_columns = table_info['column_names']
        if shuffle:
            random.shuffle(table_columns)
        table_cls_str = f"- Table Name: {table_name}\n  Table Comment: {table_comment}\n  Column Count: {table_num}\n  Column Types: {column_types}\n Column Names: {table_columns}"
        # table_cls_str = f"- Table Name: {table_name}\n  Table Comment: {table_comment}\n  Column Count: {table_num}\n  Column Types: {column_types}"
        table_info_list.append(table_cls_str)
    if shuffle:
        random.shuffle(table_info_list)
    ## Foreign key info
    cls_tables_info = "\n".join(table_info_list)
    if len(schema["foreign_keys"]) != 0:
        cls_tables_info += "\n- FOREIGN KEYS:\n"
        for foreign_key in schema["foreign_keys"]:
            for i in range(len(foreign_key)):
                if detect_special_char(foreign_key[i]):
                    foreign_key[i] = add_quotation_mark(foreign_key[i])
            cls_tables_info += "# {}.{} = {}.{}\n".format(foreign_key[0], foreign_key[1], foreign_key[2],
                                                       foreign_key[3])
    else:
        cls_tables_info += "- FOREIGN KEYS: None\n"
    return cls_tables_info




def rebuild_schema(db_schema, table_names, reason, need_column_types, max_column=8):
    ####
    schema = db_schema
    reason = reason.lower()
    table_info_list = []
    new_schema = {}
    for table_info in schema['schema_items']:
        table_name = table_info['table_name']
        if table_name not in table_names:
            continue
        column_names = table_info['column_names']
        column_types = table_info['column_types']
        # check whether the column name is in reason
        need_index = set()
        for i, column_name in enumerate(column_names):
            if column_name.lower() in reason or column_name.replace(" ", "_").lower() in reason:
                need_index.add(i)

        #### randomly select other type of columns
        special_allow_index = []
        text_allow_index = []
        for index, column_type in enumerate(column_types):
            ### add special types
            if  "char" in column_type:
                column_type = "text"
            if  "time" in column_type:
                column_type = "date"
            if column_type.upper() != "TEXT" and column_type.upper() in need_column_types:
                special_allow_index.append(index)
            if column_type.upper() == "TEXT":
                if "date" in column_names[index].lower() or "time" in column_names[index].lower():
                    if "DATE" in need_column_types:
                        special_allow_index.append(index)
                else:
                    text_allow_index.append(index)
        diff = max_column - len(need_index)
        text_num = diff // 2
        special_num = diff - text_num
        if len(special_allow_index) > special_num:
            special_index = random.sample(special_allow_index, special_num)
            need_index = need_index.union(set(special_index))
        else:
            need_index = need_index.union(set(special_allow_index))
            text_num = diff - len(special_allow_index)
        if len(text_allow_index) > text_num:
            text_index = random.sample(text_allow_index, text_num)
            need_index = need_index.union(set(text_index))
        else:
            need_index = need_index.union(set(text_allow_index))

        table_info['column_types'] = [table_info['column_types'][i] for i in need_index]
        table_info['column_names'] = [table_info['column_names'][i] for i in need_index]
        table_info['column_comments'] = [table_info['column_comments'][i] for i in need_index]
        table_info['column_contents'] = [table_info['column_contents'][i] for i in need_index]
        table_info['pk_indicators'] = [table_info['pk_indicators'][i] for i in need_index]
        table_info_list.append(table_info)
    new_schema['schema_items'] = table_info_list
    #### Foreign_key
    new_foreign_keys = []
    for foreign_key in schema['foreign_keys']:
        table1, table2 = foreign_key[0], foreign_key[2]
        if table1 in table_names and table2 in table_names:
            new_foreign_keys.append(foreign_key)
    new_schema['foreign_keys'] = new_foreign_keys
    return new_schema



def select_sql_relevant_schema(db_schema, sql, sample_column_num=15):
    # STEP 1: TOKEN 提取（考虑 table.column）
    sql_clean = sql.lower().replace(',', ' ').replace('(', ' ').replace(')', ' ')
    parts = sql_clean.split()
    tokens = set()
    for part in parts:
        for sub in part.split('.'):
            if sub in {
                'select', 'from', 'where', 'join', 'on', 'and', 'or', 'as', 'group', 'by',
                'order', 'limit', 'offset', 'inner', 'left', 'right', 'outer', 'having',
                'in', 'not', 'null', 'is', 'like', 'between', 'distinct',
                'count', 'sum', 'avg', 'min', 'max'
            }:
                continue
            tokens.add(sub)

    # STEP 2: Schema 提取
    all_table_names = {t['table_name'].lower() for t in db_schema['schema_items']}
    table_to_columns = {
        t['table_name'].lower(): [col.lower() for col in t['column_names']]
        for t in db_schema['schema_items']
    }

    table_names_in_sql = {t for t in tokens if t in all_table_names}
    column_names_in_sql = set()
    for table, cols in table_to_columns.items():
        for idx, col in enumerate(cols):
            if col in tokens:
                column_names_in_sql.add((table, col))

    # STEP 3: 构建新的 schema
    new_schema = {'schema_items': []}

    for table_info in db_schema['schema_items']:
        table_name = table_info['table_name']
        table_name_l = table_name.lower()

        if table_name_l not in table_names_in_sql:
            continue

        col_names = table_info['column_names']
        col_names_l = [c.lower() for c in col_names]

        # 找出 SQL 中用到的列索引
        used_indices = [
            i for i, col in enumerate(col_names_l)
            if (table_name_l, col) in column_names_in_sql
        ]

        # 补充列索引直到 >= 15
        all_indices = list(range(len(col_names)))
        remaining_indices = [i for i in all_indices if i not in used_indices]
        random.shuffle(remaining_indices)
        while len(used_indices) < sample_column_num and remaining_indices:
            used_indices.append(remaining_indices.pop())


        # 对 table_info 的字段按索引筛选
        new_table_info = {
            'table_name': table_info['table_name'],
            'table_comment': table_info['table_comment'],
            'table_num': len(db_schema['schema_items']),
            'column_names': [table_info['column_names'][i] for i in used_indices],
            'column_types': [table_info['column_types'][i] for i in used_indices],
            'column_comments': [table_info['column_comments'][i] for i in used_indices],
            'column_contents': [table_info['column_contents'][i] for i in used_indices],
            'pk_indicators': [table_info['pk_indicators'][i] for i in used_indices],
        }

        new_schema['schema_items'].append(new_table_info)
    #### Foreign_key
    table_names = [table_info['table_name'] for table_info in new_schema['schema_items']]
    new_foreign_keys = []
    for foreign_key in db_schema['foreign_keys']:
        table1, table2 = foreign_key[0], foreign_key[2]
        if table1 in table_names and table2 in table_names:
            new_foreign_keys.append(foreign_key)
    new_schema['foreign_keys'] = new_foreign_keys
    return new_schema



