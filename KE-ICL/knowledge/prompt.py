
COLUMN_COMPLETION_PROMPT = """You are a database expert responsible for explaining and supplementing descriptions of table columns. Below is the schema information of the database:
{schema}

Please analyze the following table columns and determine if the column name needs to be supplemented or corrected. Use the following rules to decide:

1. If the column name contains abbreviations or symbols that need explanation, set `need_complete` to `true` and provide a clear explanation of the abbreviation or symbol in the description.
2. If the column name does not match the content of the column, set `need_complete` to `true`.
3. If the column name is straightforward and clear (e.g., "county_name", "book_id"), set `need_complete` to `false`.

For each column, provide the output in JSON format:
{{
  "need_complete": [true/false],
  "column_description": "[Brief description of the column, including explanations of any abbreviations or symbols,don't include any extra information]"
}}

Example:
- Table: circuits
- Column: circuitRef
- Current Description: None
- Column Content: sepang,bahrain,catalunya,istanbul,monaco,villeneuve
Output:
{{
  "need_complete": true,
  "column_description": "circuits reference name, where 'Ref' stands for 'reference';"
}}

Now, analyze the following table columns and provide the output in JSON format:
- Table: {table_name}
- Column: {column_name}
- Current Description: {column_description}
- Column Content: {column_content}
"""


COLUMN_CONTENT_EXPLANATION_PROMPT = """You are a database expert responsible for explaining the meaning of column content. Below is the schema information of the database:
{schema}

Please analyze the following column content and determine if it needs additional explanation. Specifically, check for the following cases:
1. **Abbreviations**: If the content is an abbreviation (e.g., "CA" for "California"), set `need_explanation` to `true`.
2. **Custom Values (Enumerations)**: If the content uses custom values or enumerations (e.g., "P/F" for "Pass/Fail", "0/1" for boolean values), set `need_explanation` to `true`.
3. **Rich Natural Language Representations**: If the content has rich natural language representations (e.g., "America" referring to "USA/United Kingdom", "SF" for "San Francisco"), set `need_explanation` to `true`.
4. **Date and Time Formats**: If the content uses specific date or time formats (e.g., "YYYY-MM-DD", "HH:MM:SS"), set `need_explanation` to `true`.

If the content is straightforward and does not fall into the above categories, set `need_explanation` to `false`.

For each column content, provide the output in JSON format:
{{
  "need_explanation": [true/false],
  "content_explanation": "[Concise explanation of the content, including examples or specific column content to illustrate the meaning]"
}}

Examples:
1. **Abbreviation Example**:
   - Table: states
   - Column: stateCode
   - Content: CA, NY
   Output:
   {{
     "need_explanation": true,
     "content_explanation": "Abbreviation for 'California'. Example: 'CA' represents California, while 'NY' represents New York."
   }}

2. **Custom Values Example**:
   - Table: students
   - Column: grade
   - Content: P,F
   Output:
   {{
     "need_explanation": true,
     "content_explanation": "Custom values representing 'Pass' or 'Fail'. Example: 'P' indicates a passing grade, while 'F' indicates a failing grade."
   }}

3. **Rich Natural Language Example**:
   - Table: cities
   - Column: cityName
   - Content: America, British, France
   Output:
   {{
     "need_explanation": true,
     "content_explanation": "Natural language descriptions of countries. Example: 'America' refers to the United States, 'British' refers to the United Kingdom."
   }}

4. **Date and Time Format Example**:
   - Table: events
   - Column: eventDate
   - Content: 2023-10-15
   Output:
   {{
     "need_explanation": true,
     "content_explanation": "Date of the event in 'YYYY-MM-DD' format. Example: '2023-10-15' represents October 15, 2023, while '2023-12-25' represents December 25, 2023."
   }}

Now, analyze the following column content and provide the output in JSON format:
- Table: {table_name}
- Column: {column_name}
- Current Description: {column_description}
- Column Content: {column_content}
"""



COLUMN_EXPRESSION_VARIATION_PROMPT = """You are a database linguistic expert analyzing table columns for potential variations in natural language representation. Your task is to identify columns where the content might be expressed differently in human queries.

# Analysis Criteria
Evaluate based on these variation types:
1. **Synonyms**: Content that may be referred to with different words (e.g., "dog" → "puppy", "document" → "file")
2. **Abbreviations**: Shortened forms with corresponding full expressions (e.g., "US" → "USA", "NY" → "New York")
3. **Coded Values**: Enumeration values representing categories (e.g., "M"/"F" for gender, "1"/"0" for status flags)
4. **Format Variations**: Different representations of the same information (e.g., dates as "Jan 1" vs "01/01")

# Output Requirements
Provide JSON output with:
{{
  "has_variations": [true/false],
  "variation_types": ["list of applicable types from above"],
  "description": "Concise explanation of the variations found"
}}

# Examples
1. Synonym case:
- Column: "animal_type"
- Content: ["dog", "cat"]
{{
  "has_variations": true,
  "variation_types": ["synonym"],
  "description": "'dog' may be called 'puppy' or 'canine' in natural language"
}}

2. Coded values case:
- Column: "gender"
- Content: ["M", "F"]
{{
  "has_variations": true,
  "variation_types": ["coded values"],
  "description": "'M' represents Male, 'F' represents Female"
}}

3. Negative case:
- Column: "product_id"
- Content: ["A123", "B456"]
{{
  "has_variations": false,
  "variation_types": [],
  "description": "Standardized product identifiers without natural language variations"
}}

# Analysis Task
Analyze the following column:
- Table: {table_name}
- Column: {column_name}
- Description: {column_description}
- Content Samples: {column_content}
"""



SYNONYM_EXTRACTION_PROMPT = """You are a linguistic analysis expert specializing in database terminology. For each column value, identify only precise, context-appropriate natural language variations that would realistically appear in queries.

# Output Format
Return a JSON list where each element contains:
{{
  "col_value": "original value",
  "synonym_substitution_single": [1-3 single-word alternatives],
  "synonym_substitution_phrases": [2-3 word descriptive phrases]
}}

# Generation Rules
1. **Context Matters**: Consider table purpose and column description
2. **Precision First**: Only include synonyms that preserve exact meaning
3. **No Ambiguity**: Exclude vague or subjective terms
4. **Verifiable**: All terms must be standard in the domain
5. **Formality**: Prefer formal terms over colloquialisms

# Improved Examples
1. Country code (geo.countries):
{{
  "col_value": "US",
  "synonym_substitution_single": ["USA", "America"],
  "synonym_substitution_phrases": ["United States", "U.S. country"]
}}

2. Gender enum (user_profiles.gender):
{{
  "col_value": "M",
  "synonym_substitution_single": ["Male", "Man"],
  "synonym_substitution_phrases": ["male gender", "biological male"]
}}

3. Document type (library.doc_type):
{{
  "col_value": "PDF",
  "synonym_substitution_single": ["PortableDocumentFormat"],
  "synonym_substitution_phrases": ["PDF document", "PDF file"]
}}

4. Academic role (university.staff):
{{
  "col_value": "Professor",
  "synonym_substitution_single": ["Prof", "Faculty"],
  "synonym_substitution_phrases": ["senior lecturer", "academic staff"]
}}

5. Negative Case (inventory.serial_number):
{{
  "col_value": "XJ-2024-001",
  "synonym_substitution_single": [],
  "synonym_substitution_phrases": []
}}

# Analysis Task
Database Context:
{schema}

Analyze:
- Table: {table_name}
- Column: {column_name}
- Description: {column_description}
- Samples: {column_content}

Generate ONLY valid, context-appropriate synonyms:"""



TABLE_DESCIRPTIOBN_PROMPT = '''You are provided with the following database schema:
{schema_info}

Additionally, the data volume for each table is as follows:
{table_row_counts}

Based on this information, please answer the following question:

Question1:  What is the purpose of each data table? 

Normalized Output Format:
Answer Question1 Table Purpose:
```json
[
  {{ 
    "table_name": "table1" 
    "description": "Brief description of the table's purpose"
  }},
  .....
]
```
Please ensure that the output follows this format, with clear and concise natural language description.'''


BUSINESS_SCENARIOS_FOR_ONE_TABLE_REQUEST = """Question2: Imagine you have access to a single table within a database. What are some of the possible business scenarios that could be represented by this table, and how might you interact with the data to support these scenarios? Describe these scenarios in broad and ambiguous terms, focusing on the potential applications rather than specific queries.

Normalized Output Format:
Answer Business Scenarios related to a single table:
```json
[
  {
    "scenario": "Broad description of a business scenario",
    "related_table": "table1",
    "data_interaction": "General way data might be used in this scenario"
  },
  ...
]
```

Please ensure that the output follows this format, and provide a variety of scenarios that could be associated with different tables.
"""


BUSINESS_SCENARIOS_FOR_MULTIPLE_TABLES_REQUEST = """Question3: In the context of a database with multiple tables, what are some of the complex business scenarios that might involve interactions across different tables? Describe these scenarios in broad terms, focusing on the potential applications and the relationships between tables rather than specific queries.

Normalized Output Format:
Answer Complex Business Scenarios involving multiple tables:
```json
[
  {
    "scenario": "Broad description of a business scenario involving multiple tables",
    "related_tables": ["table1", "table2", "..."],
    "data_interaction": "General way data might be used and combined across tables in this scenario"
  },
  ...
]
```

Please ensure that the output follows this format, and provide a variety of scenarios that could span across different tables within a database, highlighting the potential for data integration and analysis.
"""



SCENARIO_EXAMPLE_GEN_PROMPT = """Given a specific business scenario and the corresponding table schema, please generate a set of diverse, realistic, and context-aware natural language query questions.

# SCENARIO #
{scenario}

# TABLE SCHEMA #
{table_schema}

For the scenario, create queries that reflect the complexity and diversity of potential data interactions. Ensure the questions are natural and adapt to real-world usage. Incorporates special expressions that fit the scenario (e.g., "champion," "runner up," "best sale", " etc.) to enhance the realism of the queries. Leverage the following conditions to introduce complexity and depth:

1. None (No conditions).
2. Time Range (if applicable, e.g., recent data or a specific period like "last month" or "last quarter").
3. Entity Conditions: Variation in types, times, or names related to people, places, organizations, or categories.
4. Data Aggregation: Requests involving averages, sums, counts, rankings (e.g., "top 5," "highest 3"), or percentiles.
5. Sorting Requirements: Questions requiring sorting by maximum, minimum, or specific rankings (e.g., "top-selling," "second-best," "fourth and sixth items").
6. Numerical Calculations: Involving complex calculations across fields, such as ratios, growth rates, percentage changes, or conditional calculations.
7. Conditional Statements: Using multiple fields or aggregations with "if, then, else" logic, thresholds, or combined conditions.

**Guidelines for Realistic Queries**:
- Avoid repetitive wording; aim for a mix of synonyms and phrasings.
- Incorporate scenarios that align with how real-world users interact with the data.
- Use varying levels of detail, from general summaries to specific breakdowns.

Normalized Output Format:
Answer Natural Language Queries for a given Scenario:
```json
[

  {{
    "question": "Diverse and realistic natural language query question reflecting the specified conditions",
    "sql_query": "SQL query corresponding to the natural language query question",
    "condition": "specific condition if applicable; if multiple conditions, list them all separated by commas"
  }}
  ...
]
```
Please ensure the output adheres to this format. For each scenario, generate a variety of questions that explore different ways users might interact with the data under the outlined conditions.
"""

KEYWORD_EXTRACTION_PROMPT = """### TASK:

**Objective**:  
Analyze the given question and hint to identify and extract **complete** keywords, keyphrases, and named entities. These elements are crucial for understanding the core components of the inquiry and the guidance provided. The extracted terms will be key for formulating searches or queries that can effectively address the question.

**Steps**:

1. **Read the Question Carefully**: Understand the primary focus and specific details of the question. Identify any named entities (such as organizations, locations, etc.), technical terms, and other phrases that encapsulate the essence of the inquiry.
2. **List Keywords and Entities**: Based on your analysis of the question, compile your findings into a single list. The list should include:
   - **Keywords**: Single words that capture critical aspects of the question. Do not split multi-word terms like "average income" or "climate change" into separate words.
   - **Keyphrases**: Short phrases or multi-word expressions representing specific concepts, locations, organizations, or other important details.
   - **Named Entities**: Ensure to preserve the exact wording or terminology as used in the question and hint. Do not split named entities, such as "United States" or "New York City," into separate components.

Question: `{question}`  

**Output Format:**  
Your output should be in the following JSON format, without any other explanation:
```json
[
  "keyword1", 
  "keyphrase1", 
  "named_entity1",
  "keyphrase2", 
  ...
]
```"""

KNOWLEDGE_TABLE_PROMPT = """You are responsible for transferring your work to a new employee who will query the local database based on user questions using SQL. As part of this handover, you need to create a **knowledge table** to help the new employee understand ambiguous or non-obvious terms in user queries and how they map to SQL logic.

The knowledge table consists of two columns: **KEYWORDS** and **SQL Clause**, extracted and inferred from historical data, which includes:
- the user question,
- the actual SQL query that answers it,
- and a list of simple keywords.

---

### KEY RULES:

You **MUST** follow the instructions below:

- You **MUST expand and complete the KEYWORDS list**, even if the original user question or simple keywords do **not** cover all fields or logic used in the SQL.
- The **KEYWORDS must semantically correspond** to the logic expressed in the SQL clause.
- It is allowed and encouraged to introduce **new keywords** that are semantically meaningful and better reflect the **SQL clause's logic**, even if they do not appear in the original question.
- You should ignore redundant or overly obvious keywords (e.g., "user", "count", "date") **unless** they are part of a derived or ambiguous expression.
- Each keyword should reflect one of the following:
  - an important **logic condition**,
  - a **derived meaning** involving calculations or aggregation,
  - a **semantic label** for technical field names,
  - or a **combined meaning** of multiple SQL conditions.

---

### SQL Clause Formatting:

- The **SQL Clause** should precisely express the logic behind the keyword.
- Use either:
  - `table.column`
  - or expressions like `COUNT(...)`, `AVG(...)`, `EXISTS (...)`, `CASE WHEN ...`, etc.
- Do **not** include top-level SQL statements like `SELECT`, `WHERE`, `GROUP BY` directly unless it's part of logic mapping.
- Always write fields as `table.column`.

---

### Output Format

Your output must be a JSON array, with each object mapping a keyword to its SQL clause:

```json
[
   {{"keyword1": "SQL Clause"}},
   {{"keyword2": "SQL Clause"}},
   ...
]
````

---

### Examples (with expanded and inferred keywords):

#### Example 1: Expanded condition

**Question**: "How many users renewed their subscription last quarter?"
**SQL**: `SELECT COUNT(*) FROM user_activity WHERE user_activity.subscription_status = 'renewed' AND user_activity.renewal_date BETWEEN '2023-10-01' AND '2023-12-31'`
**Simple Keywords**: \["renewed", "last quarter"]

```json
[
  {{"subscription renewal": "user_activity.subscription_status = 'renewed'"}},
  {{"renewal time window": "user_activity.renewal_date BETWEEN '2023-10-01' AND '2023-12-31'"}},
  {{"renewed user count": "COUNT(*)"}}
]
```

---

#### Example 2: Combined logic and field condition

**Question**: "Which employees are eligible for unpaid leave?"
**SQL**: `SELECT * FROM employee WHERE employee.contract_type = 'full-time' AND employee.leave_balance = 0`
**Simple Keywords**: \["unpaid leave", "eligible"]

```json
[
  {{"leave balance exhausted": "employee.leave_balance = 0"}},
  {{"employment type (full-time only)": "employee.contract_type = 'full-time'"}}
]
```

---

#### Example 3: Aggregation and grouping

**Question**: "What is the average order value by customer?"
**SQL**: `SELECT customer_id, AVG(order_amount) FROM orders GROUP BY customer_id`
**Simple Keywords**: \["average", "order value"]

```json
[
  {{"average order value": "AVG(orders.order_amount)"}},
  {{"grouped by customer": "GROUP BY orders.customer_id"}}
]
```

---

#### Example 4: Conditional user behavior

**Question**: "List all active users from the last 30 days"
**SQL**: `SELECT * FROM users WHERE users.last_login >= DATE_SUB(CURRENT_DATE, INTERVAL 30 DAY) AND users.status = 'active'`
**Simple Keywords**: \["active users", "last 30 days"]

```json
[
  {{"activity window": "users.last_login >= DATE_SUB(CURRENT_DATE, INTERVAL 30 DAY)"}},
  {{"active status": "users.status = 'active'"}}
]
```

---

#### Example 5: Subquery and derived meaning

**Question**: "Which customers have made repeat purchases?"
**SQL**: `SELECT * FROM customers WHERE EXISTS (SELECT 1 FROM orders WHERE orders.customer_id = customers.id GROUP BY orders.customer_id HAVING COUNT(*) > 1)`
**Simple Keywords**: \["repeat purchases"]

```json
[
  {{"repeat buyers": "EXISTS (SELECT 1 FROM orders WHERE orders.customer_id = customers.id GROUP BY orders.customer_id HAVING COUNT(*) > 1)"}}
]
```

---

#### Example 6: Derived status label

**Question**: "Which orders are overdue?"
**SQL**: `SELECT * FROM orders WHERE orders.due_date < CURRENT_DATE AND orders.status != 'completed'`
**Simple Keywords**: \["overdue"]

```json
[
  {{"overdue orders": "orders.due_date < CURRENT_DATE AND orders.status != 'completed'"}}
]
```

---

### Final Note:

Again, you **must include all meaningful keywords** based on the **SQL logic**, even if they are **not** present in the user question. The goal is to **fully document the mapping between semantic intent and SQL behavior**.

---

### Input

History Record:

Question: {question}

Answer SQL: {sql}

Simple Keywords: {keywords}

### Output

"""


