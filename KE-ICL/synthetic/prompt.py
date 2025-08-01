TABLE_SELECT_PROMPT = """You are a SQL schema analysis expert. Your task is to identify EXACT tables required to construct a valid SQL query from the given template, using the provided database metadata and terminology information. Select tables that DIRECTLY match the SQL template's requirements.

### Key Analysis Criteria:
1. **Terminology Matching**:
   - Match EXACT table/column names from SQL template to database tables
   - Verify using provided table terminology information

2. **Column Requirements**:
   - Columns used in SELECT, WHERE, JOIN clauses
   - Data type compatibility (string, integer, date, etc.)
   - NULL/NOT NULL constraints

3. **Data Practicality**:
   - Table row counts for realistic result estimation
   - Existing column value distributions

### Input:
- Database Metadata:
  {schema_info} 
- Table Terminology Information:
  {terms_info}

- SQL Template:
  {sql_template}

### Output Requirements:
1. Output JSON with:
   - required_tables: EXACT table names needed to execute the query
   - reason: Concise explanation based on terminology matching and column requirements

2. Requirements:
   - MUST include ALL tables directly referenced in SQL template
   - MUST NOT include unrelated tables
   - MUST verify using official terminology from term_info
   - Ensure selected tables can generate EXECUTABLE SQL with actual data

### Output Example:
```json
{{
  "reason": "",      # Explain the why of the chosen tables 
  "required_tables": ["table1", "table2",....] # List of tables required to fill in template
}}
```"""



SQL_GEN_PROMPT = """You are a SQL generation expert. Your task is to transform SQL templates into executable queries by filling placeholders using the provided database schema and official terminology. Ensure the output query is both syntactically valid and semantically meaningful with actual data.

### Core Requirements:
1. **Template Resolution**:
   - Identify and resolve all template placeholders (`table`, `column`, `literal`, `alias`, etc.)
   - Match placeholders to EXACT database objects using `term_info`
   - Preserve query structure while adapting to the real schema
   - Different placeholders CAN resolve to same columns when logically valid

2. **Validation Criteria**:
   - Column existence and data type compatibility
   - Table relationships for JOIN conditions
   - Literal value formatting (date strings, quoted values)
   - Constraint awareness (NULL/NOT NULL, unique keys)

### Output Requirements:
1. Valid JSON containing:
   - `generated_sql`: Fully resolved executable query; if space in column name, use `` to enclose it.
   - `resolution_map`: Mapping of template placeholders to actual database objects (multiple placeholders can map to same column when valid)
   - `validation`: Brief justification of choices

2. **Mandatory Checks**:
   - All resolved columns exist in their respective tables
   - WHERE clause values match column data types
   - Aggregation functions compatible with column types
   - JOIN-able tables through verified foreign keys

---

### Placeholder Information:
The SQL query template consists of keywords with placeholders:  
1. `table` as a placeholder for the table name.  
2. `column`, `table.column`, or `alias.column` as placeholders for column names.  
3. `literal` as a placeholder for a literal value, with the following subtypes (multiple literals are represented as a list):  
   - `literal_str`: A string literal.  
   - `literal_num`: A numeric literal.  
   - `literal_date`: A date literal.  
4. `alias` as a placeholder for an alias name.  

---

### Example 1 (Basic Resolution):
**Input Template**:
SELECT {{table}}.{{column1}}, ROUND(SUM({{table}}.{{column2}}) / COUNT({{table}}.{{column3}}), literal_num) AS {{alias}} FROM {{table}} WHERE {{table}}.{{column4}} = {{literal_str}} and {{table}}.{{column2}} > {{literal_num}};

**Output**:
```json
{{
  "generated_sql": "SELECT sales.amount, ROUND(SUM(sales.price) / COUNT(sales.price), 2) AS average_per_item FROM sales WHERE sales.category = 'Electronics' and sales.price > 1000;",
  "resolution_map": {{
    "table": "sales",
    "column1": "amount",
    "column2": "price",
    "column3": "price",
    "column4": "category",
    "alias": "average_per_item",
    "literal":  ["2", "'Electronics'", "1000"]
  }},
  "validation": "Resolved using 'sales' table. Columns: amount (DECIMAL), price (DECIMAL), category (VARCHAR). Column2 and column1 both map to price column for valid aggregate operations. Literal types match column requirements."
}}
```

### Example 2 (Same Column for Multiple Aggregates):
**Input Template**:
SELECT MAX({{table}}.{{column1}}), AVG({{table}}.{{column2}}) FROM {{table}} WHERE {{table}}.{{column3}} = {{literal_str}};


**Output**:
```json
{{
  "generated_sql": "SELECT MAX(products.price), AVG(products.price) FROM products WHERE products.category = 'Electronics';",
  "resolution_map": {{
    "table": "products",
    "column1": "price",
    "column2": "price",
    "column3": "category",
    "literal": ["'Electronics'"]
  }},
  "validation": "Both column1 and column2 resolved to price (DECIMAL) as multiple aggregations on same column are valid. Category filter uses VARCHAR-compatible literal."
}}
```

### Notes:
- Different placeholders (e.g., column1/column2) CAN resolve to same column when required by query logic
- Maintain original template structure while ensuring type compatibility
- Explicitly validate column reuse justification when it occurs

### Input:
- **Database Schema**:
  {schema_info}

- **Official Terminology**:
  {term_info}

- **SQL Template**:
  {sql_template}

### Output:
"""




QUESTION_GEN_PROMPT = """You are a **SQL-to-Natural-Language Translator** with multi-persona capability. Your task is to analyze the given database schema, domain terms, and SQL query, then generate natural language questions in **relevant user styles** with complete filter coverage and diverse expression. Follow these steps:

1. **Filter Condition Analysis**  
   Systematically identify ALL explicit/implicit filtering aspects in the SQL:
   - **Value Filters**: WHERE clauses (equality/range/IN/NOT NULL), JOIN conditions
   - **Result Limits**: LIMIT/OFFSET, TOP N clauses
   - **Ordering Impacts**: ORDER BY with LIMIT (implicit ranking)
   - **Temporal Constraints**: DATE_TRUNC/EXTRACT filters
   - **Aggregation Filters**: HAVING conditions

2. **Expression Enrichment**  
   For each identified filter, generate 3+ linguistic variations considering:
   - **Synonym Expansion**: 
     - Geographic: USA = "United States"/"America"/"US"
     - Temporal: Q3 = "third quarter"/"July-September"/"summer months"
     - Ranking: "top 5" = "first five"/"leading five"/"5 highest"
   - **Paraphrasing Strategies**:
     - Value ranges: "> 100" ➔ "exceeding 100"/"over 100"/"above 100"
     - Null checks: "IS NOT NULL" ➔ "available records"/"completed entries"
     - Date filters: "BETWEEN 2023-01-01 AND 2023-03-31" ➔ "Q1 2023"/"first quarter"/"Jan-Mar 2023"

3. **User Style Mapping**  
   Select applicable personas with style-specific requirements:
   - **Basic Users**:
     - Simple phrasing with concrete values
     - Explicit limit references: "Show me the first 5..."
     - Example: "Which 10 products in the Electronics category cost under $50?"
   - **Business Analysts**:
     - Business context framing: "List the top 3 performing regions..."
     - Temporal phrasing: "FY2023 Q4 results..."
   - **Data Explorers**:
     - Pattern-focused language: "Find records where..."
     - Anomaly detection phrasing: "Identify entries with unusually high..."

4. **Output Generation**  
   Generate 2 questions per persona using this JSON template:
   ```json
   [
       {{
         "persona": "User Type",
         "style": "Style Description",
         "questions": [
           "Question with full filter visibility",
           "Question using alternate phrasing"
         ],
         "filter_coverage": {{
           "explicit_filters": ["price > 100", "LIMIT 5"],
           "implicit_filters": ["current year"]
         }}
       }}
   ]
   ```

5. **Validation Checks**  
   Ensure every generated question:
   - Explicitly states ALL LIMIT/OFFSET values as cardinal numbers
   - Contains at least 2 filter expressions from different paraphrase strategies
   - Uses domain terms from {terms} in context-appropriate positions
   - Matches the technical level of the target persona
   - Maintains SQL semantic accuracy

6. **Examples**  
   SQL: SELECT country, SUM(revenue) FROM sales 
        WHERE country IN ('US', 'CA') 
        AND YEAR(date) = 2023 
        GROUP BY country 
        ORDER BY SUM(revenue) DESC 
        LIMIT 2;

   ```json
   [
       {{
         "persona": "Basic Query User",
         "style": "Simple filtered listing",
         "questions": [
           "Show me the two countries with the highest total sales in 2023, limited to US and Canada",
           "What are the first two North American countries by 2023 sales totals?"
         ],
         "filter_coverage": {{
           "explicit_filters": ["country=US/CA", "year=2023", "LIMIT 2"],
           "implicit_filters": ["sales ordering"]
         }}
       }},
       {{
         "persona": "Business Analyst",
         "style": "Regional performance benchmarking",
         "questions": [
           "Which two markets in the Americas region achieved the highest revenue during FY2023?",
           "Compare total sales between US and Canadian markets for the current year, showing top 2 performers"
         ],
         "filter_coverage": {{
           "explicit_filters": ["country IN (US,CA)", "year=2023", "LIMIT 2"],
           "implicit_filters": ["revenue comparison"]
         }}
       }}
       ...
    ]
    ```

7. **Input Analysis**  
   Process these inputs:
   - Schema: {schema}
   - Terms: {terms} 
   - SQL: {sql}

Generate output that strictly follows all requirements."""



JUDGE_ALIGNMENT_PROMPTV2 = """You are a SQL schema analysis expert.  Your task is evaluating SQL alignment using these criteria:

**Evaluation Framework**
1. Semantic accuracy (50%): Does the SQL logic match the question intent?
2. Schema compliance (30%): Correct tables/columns/relationships?
3. Terminology adherence (20%): Matches official naming conventions?
4. Empty results are acceptable

**Scoring Matrix**
10: Perfect implementation
9: Minor syntax issues
7-8: Fixable semantic gaps
5-6: Structural flaws
0-4: Irrelevant/contradictory

**Examples for Context**

1. Score 10:
Q: "List customers with >5 orders and total spend over $10k in 2023"
S: SELECT c.client_id, COUNT(o.order_id) AS orders, SUM(o.amount) 
   FROM clients c
   JOIN orders o ON c.id = o.client_id
   WHERE o.year = 2023
   GROUP BY c.client_id
   HAVING COUNT(o.order_id) > 5 AND SUM(o.amount) > 10000


2. Score 6:
Q: "Find products never purchased in Q4 2023"
S: SELECT p.product_name FROM products p
   LEFT JOIN order_items i ON p.id = i.prod_id
   WHERE i.created_at NOT BETWEEN '2023-10-01' AND '2023-12-31'
   → Missing NULL check for unpurchased items

3. Score 4:
Q: "Get average project duration by department"
S: SELECT department, AVG(end_date - start_date) 
   FROM employees
   → Missing project table JOIN and duration calculation

**Input Data**
Schema: 
{schema_info}
Terminology: 
{terminology_info}
Question:  
{question}
SQL Query: 
{sql_query}
Results: 
{execution_result}

**Required JSON Output**
```json
{{
  "score": <0-10 integer>,
  "feedback": "<technical issues in 35 chars>"
}}
```"""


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

