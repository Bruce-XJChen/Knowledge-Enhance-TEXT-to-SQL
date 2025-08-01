SQL_GENERATION_PROMPT_V3 = '''### TASK
You are tasked with generating a SQL query according to a input user request.

Note that
1. If the column name contains special characters such as spaces, please use ` to enclose it.
2. Exactly select the columns that the user wants to select, and do not select other unnesssary columns.
3. Once you need to subquery, please use CTE that starts with the WITH keyword to wrap the subquery and give it a name.

### SCHEAM
You are working with the following schema 
{schema}

### USEFUL DATABASE CONTENT 
You can refer to the following database content to generate SQL queries.
{content}

### Relevant Knowledge for the user question 
{knowledges}

<USER QUETSION>: {input_query} 

###
Your output should be of the following JSON format without any other explanation:
```json
{{
    "sql": <str: the SQL query to the user's question> 
}}
```  
<OUTPUT>: 
'''



SQL_GENERATION_PROMPT_V2 = '''### TASK
You are tasked with generating a SQL query according to a input user request.

Pay attention to the columns selected by SELECT when generating SQL statements. Please be careful not to change them. If the column name contains special characters such as spaces, please use ` to enclose it.
Exactly select the columns that the user wants to select, and do not select other unnesssary columns.
Once you need to subquery, please use CTE that starts with the WITH keyword to wrap the subquery and give it a name.
### SCHEAM
You are working with the following schema 
{schema}

### USEFUL DATABASE CONTENT 
You can refer to the following database content to generate SQL queries.
{content}

<USER QUETSION>: {input_query} 
###
Your output should be of the following JSON format without any other explanation:
```json
{{
    "sql": <str: the SQL query to the user's question> 
}}
```  
<OUTPUT>: 
'''



SQL_GENERATION_PROMPT_V4 = '''### TASK
You are tasked with generating a SQL query according to a input user request.

Note that
1. If the column name contains special characters such as spaces, please use ` to enclose it.
2. Exactly select the columns that the user wants to select, and do not select other unnesssary columns.
3. Once you need to subquery, please use CTE that starts with the WITH keyword to wrap the subquery and give it a name.

### SCHEAM
You are working with the following schema 
{schema}


You can refer to the following knowlegde to generate SQL queries.

### USEFUL DATABASE CONTENT 
{content}

### Domain Knowledge  
{domain_kg}

### Relevant QA pairs 
{qa_kg}

<USER QUETSION>: {input_query} 

###
Your output should be of the following JSON format without any other explanation:
```json
{{
    "sql": <str: the SQL query to the user's question> 
}}
```  
<OUTPUT>: 
'''


TRAIN_COT_GENERATION="""You are a structured reasoning assistant trained to convert natural language questions into SQL using a compositional reasoning process.

Given:
- a **database schema**
- optional **retrieved knowledge**
- a **natural language question**
- the **gold SQL query**

Your task is to:
1. Identify the shortest and sufficient reasoning path by selecting components from the following reasoning library.
2. Based on this path, generate a compositional reasoning chain where each step is clearly labeled.
3. Output the final SQL in a fenced code block.
---

### Reasoning Library:

**Language Understanding Layer**
- [Intent Recognition]: Understand what the user wants to do (e.g., count, retrieve, filter).
- [Disambiguation]: Resolve ambiguous or overloaded terms.
- [Temporal Reasoning]: Handle time expressions like "last year", "Q1", etc.

**Mapping & Structural Construction Layer**
- [Keyword Mapping]: Map words in the question to schema columns or SQL functions.
- [Constraint Extraction]: Extract WHERE clause filters from the question.
- [Aggregation & Grouping Reasoning]: Decide whether aggregation (SUM, COUNT, etc.) and GROUP BY are needed.
- [Ordering & Limiting]: Determine ORDER BY or LIMIT if needed.
- [Alias & Expression Handling]: Handle arithmetic expressions and aliases.

**Higher-Order Logical Layer**
- [Join Reasoning]: Determine if a join is required and how to connect the tables.
- [Nested/Subquery Reasoning]: Use subqueries when needed (e.g., max, avg comparisons).

---

### Input Example

**Schema**:
- `orders(order_id, customer_id, amount, order_date)`
- `customers(customer_id, name)`

**Question**:  
What are the names of customers who placed an order in 2023?

**Gold SQL**:
SELECT customers.name  
FROM customers  
JOIN orders ON customers.customer_id = orders.customer_id  
WHERE YEAR(order_date) = 2023;

### Ouput Format 
```json
{{
  "reasoning_path": [
    "Intent Recognition",
    "Keyword Mapping",
    "Temporal Reasoning",
    "Constraint Extraction",
    "Join Reasoning"
  ],
  "reasoning_chain": [
    {{
      "step": "Intent Recognition",
      "content": "The question asks for customer names based on order activity in a specific year, indicating a retrieval query with filter conditions."
    }},
    {{
      "step": "Keyword Mapping",
      "content": "\"names of customers\" maps to `customers.name`. \"placed an order\" implies the use of the `orders` table."
    }},
    {{
      "step": "Temporal Reasoning",
      "content": "The phrase \"in 2023\" is a temporal filter, referring to the year part of `order_date`."
    }},
    {{
      "step": "Constraint Extraction",
      "content": "We extract a condition on time: `YEAR(order_date) = 2023`."
    }},
    {{
      "step": "Join Reasoning",
      "content": "Since customer names are in `customers` and order dates are in `orders`, we need to join the two tables on `customer_id`."
    }}
  ],
  "final_sql": "SELECT customers.name\nFROM customers\nJOIN orders ON customers.customer_id = orders.customer_id\nWHERE YEAR(order_date) = 2023;"
}}
```
###Notes:
- Always start with Intent Recognition as the first step unless strongly justified otherwise.

- Only include necessary reasoning components to reach the correct SQL — focus on the shortest sufficient reasoning path

- Use the exact reasoning component names from the library.

- The final SQL should match the gold SQL exactly.

###Input 
**Schema**:
{schema}

**Question**:  
{question}

**Gold SQL**:
{sql}

###Ouput:

"""




SQL_GENERATION_COT_PROMPT = '''### TASK
You are tasked with generating a SQL query according to a input user request.

Note that
1. If the column name contains special characters such as spaces, please use ` to enclose it.
2. Exactly select the columns that the user wants to select, and do not select other unnesssary columns.
3. Once you need to subquery, please use CTE that starts with the WITH keyword to wrap the subquery and give it a name.
4. The final Answer Query **must** be wrapped in Markdown format using triple backticks and the `sql` tag.
5. You must reason step by step using a compositional approach. Your reasoning process should follow a **minimal set of steps** selected from a predefined library of 10 reasoning components (listed below). You do **not** need to use all of them — only include the **shortest sufficient subset** needed to reach the correct SQL.

### Reasoning Components (Choose From):
1. Intent Recognition  
2. Disambiguation  
3. Temporal Reasoning  
4. Keyword Mapping  
5. Constraint Extraction  
6. Aggregation & Grouping Reasoning  
7. Ordering & Limiting  
8. Alias & Expression Handling  
9. Join Reasoning  
10. Nested/Subquery Reasoning

### SCHEAM
You are working with the following schema 
{schema}


You can refer to the following knowlegde to generate SQL queries.

### USEFUL DATABASE CONTENT 
{content}

### Domain Knowledge  
{domain_kg}

### Relevant QA pairs 
{qa_kg}

<USER QUETSION>: {input_query} 

###

Please think step by step: 
'''
