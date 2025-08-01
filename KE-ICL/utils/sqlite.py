CORE_FUNCTIONS = [
    # ======== 保留的核心函数 ========
    # 数值计算
    'abs(X): Returns the absolute value of X.',
    'round(X): Rounds the numeric value X to the nearest integer.',
    'round(X,Y): Rounds X to Y decimal places.',

    # 字符串处理
    'substr(X,Y): Returns substring starting at Y position.',
    'substr(X,Y,Z): Returns substring starting at Y with length Z.',
    'trim(X): Removes leading/trailing whitespace.',
    'replace(X,Y,Z): Replaces Y with Z in string X.',
    'upper(X): Converts to uppercase.',
    'lower(X): Converts to lowercase.',

    # 类型转换（新增）
    'CAST(expr AS type): Explicit type conversion (e.g. CAST(column AS INTEGER))',

    # 条件处理
    'coalesce(X,Y,...): Returns first non-null value.',
    'iif(X,Y,Z): Conditional expression (Y if X else Z)',
    'nullif(X,Y): Returns NULL if X=Y else X.',

    # 基础工具
    'length(X): Returns string length in characters.',
    'typeof(X): Returns value type as string.',

    # ======== 新增实用函数 ========
    'random(): Returns pseudo-random integer.',
    'hex(X): Converts value to hexadecimal',

]

AGGREGATE_FUNCTIONS = [
 'avg(X): Returns the average value of all non-NULL values in X.',
 'count(*): Returns the total number of rows in the result set, including rows with NULL values.',
 'count(X): Returns the number of non-NULL values in X.',
 'group_concat(X): Concatenates all non-NULL values of X into a single string, separated by commas.',
 'group_concat(X,Y): Concatenates all non-NULL values of X into a single string, separated by the string Y.',
 'max(X): Returns the maximum value of all non-NULL values in X.',
 'min(X): Returns the minimum value of all non-NULL values in X.',
 'sum(X): Returns the sum of all non-NULL values in X.',
]

DATE_FUNCTIONS = [
 'julianday(D): Returns the Julian day number (the number of days since noon in Greenwich on November 24, 4714 B.C.).',
 'unixepoch(D): Returns the number of seconds since the Unix epoch (January 1, 1970).',
 'strftime(D): Formats a date and time according to a specified format string.',
]

ARITHMETIC_OPERATORS = ['+', '-', '*', '/', '%']

COMPARISON_OPERATORS = ['=', '<>', '>', '<', '>=', '<=', '!=', 'IS', 'IS NOT']

LOGICAL_OPERATORS = ['AND', 'OR', 'BETWEEN', 'IN', 'NOT IN', 'LIKE', 'IS NULL', '||']



FUNC_OP_DICT = {
    'CORE_FUNCTIONS': CORE_FUNCTIONS,
    'AGGREGATE_FUNCTIONS': AGGREGATE_FUNCTIONS,
    'DATE_FUNCTIONS': DATE_FUNCTIONS,
    'ARITHMETIC_OPERATORS': ARITHMETIC_OPERATORS,
    'COMPARISON_OPERATORS': COMPARISON_OPERATORS,
    'LOGICAL_OPERATORS': LOGICAL_OPERATORS
}


KEYWORD_COLUMN_TYPE = {
    ">": ["INTEGER", "REAL", "DATE"],
    "<": ["INTEGER", "REAL", "DATE"],
    ">=": ["INTEGER", "REAL", "DATE"],
    "<=": ["INTEGER", "REAL", "DATE"],
    "=": ["INTEGER", "REAL", "TEXT", "DATE", "BLOB"],
    "==": ["INTEGER", "REAL", "TEXT", "DATE", "BLOB"],
    "!=": ["INTEGER", "REAL", "TEXT", "DATE", "BLOB"],
    "<>": ["INTEGER", "REAL", "TEXT", "DATE", "BLOB"],
    "!<": ["INTEGER", "REAL", "DATE"],
    "!>": ["INTEGER", "REAL", "DATE"],
    "+": ["INTEGER", "REAL", "TEXT", "DATE"],
    "-": ["INTEGER", "REAL", "DATE"],
    "*": ["INTEGER", "REAL"],
    "/": ["INTEGER", "REAL"],
    "%": ["INTEGER", "REAL"],
    "and" : ["BOOLEAN"],
    "or": ["BOOLEAN"],
    "between": ["INTEGER", "REAL", "DATE", "TEXT"],
    "exists": ["BOOLEAN"],
    "in": ["TEXT", "INTEGER", "REAL"],
    "not in": ["TEXT", "INTEGER", "REAL"],
    "like": ["TEXT"],
    "glob": ["TEXT"],
    "||": ["TEXT"],
    "unique": ["TEXT", "INTEGER", "REAL", "DATE", "BLOB"],
    "abs": ["INTEGER", "REAL"],
    "changes": ["INTEGER"],
    "char": ["TEXT"],
    "concat": ["TEXT"],
    "concat_ws": ["TEXT"],
    "format": ["TEXT"],
    "glob": ["TEXT"],
    "hex": ["TEXT"],
    "ifnull": ["TEXT", "INTEGER", "REAL", "DATE", "BLOB"],
    "iif": ["TEXT", "INTEGER", "REAL", "DATE", "BLOB"],
    "instr": ["TEXT"],
    "last_insert_rowid": ["TEXT"],
    "length": ["TEXT"],
    "like": ["TEXT"],
    "likelihood": ["REAL"],
    "likely": ["BOOLEAN"],
    "load_extension": ["BOOLEAN"],
    "lower": ["TEXT"],
    "ltrim": ["TEXT"],
    "max": ["INTEGER", "REAL", "DATE"],
    "min": ["INTEGER", "REAL", "DATE"],
    "case": ["BLOB"],
    "nullif": ["TEXT", "INTEGER", "REAL", "DATE", "BLOB"],
    "octet_length": ["INTEGER"],
    "printf": ["TEXT"],
    "quote": ["TEXT"],
    "replace": ["TEXT"],
    "round": ["REAL"],
    "rtrim": ["TEXT"],
    "sign": ["INTEGER"],
    "soundex": ["TEXT"],
    "sqlite_compileoption_get": ["TEXT"],
    "sqlite_compileoption_used": ["BOOLEAN"],
    "sqlite_offset": ["INTEGER"],
    "sqlite_source_id": ["TEXT"],
    "sqlite_version": ["TEXT"],
    "substr": ["TEXT"],
    "substring": ["TEXT"],
    "total_changes": ["INTEGER"],
    "trim": ["TEXT"],
    "typeof": ["TEXT"],
    "unhex": ["TEXT", "BLOB"],
    "unicode": ["INTEGER"],
    "unlikely": ["BOOLEAN"],
    "upper": ["TEXT"],
    "zeroblob": ["BLOB"],
    "avg": ["REAL", "INTEGER"],
    "count": ["TEXT", "INTEGER", "REAL", "DATE"],
    "group_concat": ["TEXT"],
    "string_agg": ["TEXT"],
    "sum": ["INTEGER", "REAL"],
    "total": ["REAL"],
    "date": ["DATE"],
    "time": ["DATE"],
    "datetime": ["DATE"],
    "julianday": ["REAL"],
    "unixepoch": ["INTEGER"],
    "strftime": ["TEXT"],
    "timediff": ["INTEGER"],
    "random": ["INTEGER"],
    "randomblob": ["BLOB"],
    "null": ["BLOB"],
    "is": ["BLOB"]
}



sqlite_keywords = [
    # SQL语法关键字
    "select", "insert", "update", "delete", "from", "where", "group by", "having", "order by",
    "limit", "offset", "distinct", "union", "all", "create", "alter", "drop", "truncate",
    "rename", "into", "values", "set", "join", "inner join", "left join", "right join", "full join",
    "on", "using", "in", "is", "null", "not", "exists", "between", "like", "case", "when", "then",
    "else", "end", "and", "or",

    # 函数 - 数学
    "abs", "round", "ceil", "floor", "sqrt", "pow", "random","substr"

    # # 函数 - 字符串
    # "length", "lower", "upper", "replace", "trim", "ltrim", "rtrim", "instr", "printf", "hex",

    # 函数 - 日期时间
    "date", "time", "datetime", "julianday", "strftime",

    # 函数 - 聚合
    "count", "sum", "avg", "min", "max",

    # 函数 - 类型转换
   "cast",

    # # # 操作符 - 比较
    "=", "!=", "<>", ">", ">=", "<", "<=",
    #
    # # 操作符 - 算术
    "+", "-", "*", "/", "%",

    # 操作符 - 逻辑
    "and", "or", "not",

    # 操作符 - 特殊
    "in", "like", "glob", "regexp", "is", "is not", "between", "exists",

    # SQLite 特有/其他关键字
]

import re


def extract_sqlite_keywords(sql: str, keyword_list: list) -> str:
    # 统一小写处理
    sql_lower = sql.lower()

    # 用正则分词，按单词或操作符切割
    tokens = re.findall(r'\b\w+\b|!=|<>|>=|<=|==|[=<>*/%+-]', sql_lower)

    # 构造 keyword_set 和 multi-word map
    keyword_set = set(keyword_list)
    multi_word_keywords = [kw for kw in keyword_list if ' ' in kw]
    single_word_keywords = keyword_set - set(multi_word_keywords)

    # 先处理多词关键字（如 group by）
    i = 0
    matched_keywords = []
    while i < len(tokens):
        matched = False
        # 尝试匹配多词关键字
        for kw in multi_word_keywords:
            parts = kw.split()
            if tokens[i:i + len(parts)] == parts:
                matched_keywords.append(kw)
                i += len(parts)
                matched = True
                break
        if not matched:
            token = tokens[i]
            if token in single_word_keywords:
                matched_keywords.append(token)
            i += 1

    return ' '.join(matched_keywords)