import sqlglot
from sqlglot import expressions, tokens
from sqlglot import parse_one
from sqlglot.optimizer import optimize


# 定义关键字
keywords = {
    "SELECT", "FROM", "WHERE", "GROUP BY", "HAVING", "JOIN", "ON",
    "UNION", "INTERSECT", "EXCEPT", "WITH", "ORDER BY", "LIMIT",
    "OFFSET", "ASC", "DESC"
}

# 定义需要检查的复合关键字
compound_keywords = {"ORDER BY", "GROUP BY"}


def extract_sql_skeleton(sql_query):
    try:
        # 使用 sqlglot 进行优化
        optimized_sql = optimize(sql_query).sql(pretty=True)

        # 提取骨架
        skeleton = []
        for line in optimized_sql.split("\n"):
            # 拆分每行前两个 token
            tokens = line.strip().split(" ")
            first_token = tokens[0].upper()
            last_token = tokens[-1].upper()
            # 检查复合关键字
            if len(tokens) >= 2 and f"{tokens[0].upper()} {tokens[1].upper()}" in compound_keywords:
                skeleton.append(line.strip())
            # 检查单一关键字
            elif first_token in keywords or first_token == ")":
                if first_token == "WITH":
                    skeleton.append("WITH _ AS (")
                else:
                    skeleton.append(first_token)
            elif last_token in ["DESC", "ASC"]:
                skeleton.append(last_token)


    except:
        sql_query = sql_query.upper()
        tokens = sql_query.strip().split(" ")
        skeleton = []
        for i, token in enumerate(tokens):
            if token in keywords:
                skeleton.append(token)
            if token == "ORDER" and tokens[i + 1] == "BY":
                skeleton.append("ORDER BY")
            if token == "GROUP" and tokens[i + 1] == "BY":
                skeleton.append("GROUP BY")
            if token == "WITH":
                skeleton.append("WITH _ AS (")

    skeleton_str = " _ ".join(skeleton)
    skeleton_str = skeleton_str.replace("( _", "(")
    skeleton_str = skeleton_str.replace(") _", ")")

    return skeleton_str + " _"


def build_diff_skeleton(sql, schema):
    table_names = []
    origin_column_names = []
    table_dot_column_names = []
    for table_info in schema['schema']['schema_items']:
        table_names.append(table_info['table_name'])
        column_names = table_info['column_names']
        for column_name in column_names:
            origin_column_names.append(column_name)
            table_dot_column_names.append(table_info['table_name'] + '.' + column_name)
    # 初始化 Tokenizer，并指定方言（如需要）
    sql = sql.lower()
    tokenizer = sqlglot.Tokenizer(dialect="sqlite")
    # 解析 SQL 获取 Token 列表
    raw_tokens = tokenizer.tokenize(sql)
    # skeleton1 : remain keywords , table name, col name

    skeleton1_token = []
    for token in raw_tokens:
        if token.token_type == tokens.TokenType.NUMBER:
            skeleton1_token.append("literal_num")
        elif token.token_type == tokens.TokenType.STRING:
            skeleton1_token.append("literal_str")
        else:
            skeleton1_token.append(token.text)
    skeleton1 = " ".join(skeleton1_token)
    while " . " in skeleton1:
        skeleton1 = skeleton1.replace(" . ", ".")
    # print(skeleton1)
    skeleton2 = skeleton1[:]
    # skeleton2 : remain keywords  replace table name, col name in skeleton1
    for table_dot_column in table_dot_column_names:
        skeleton2 = skeleton2.replace(table_dot_column, "column")
    for table in table_names:
        skeleton2 = skeleton2.replace(table, "table")
    for column in origin_column_names:
        skeleton2 = skeleton2.replace(column, "coloumn")

    # print(skeleton2)
    skeleton3 = extract_sql_skeleton(sql)
    # print(skeleton3)
    return skeleton1, skeleton2, skeleton3