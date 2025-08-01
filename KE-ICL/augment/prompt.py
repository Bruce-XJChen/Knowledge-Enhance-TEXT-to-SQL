#### Multiple-style Question
QUESTION_STYLE_TRANSFORM_PROMPT = '''
**Question Style Converter**

**Role**: You are a linguistic expert tasked with transforming user questions into different linguistic styles. Your transformations must preserve the **semantic alignment with the SQL query** while creatively rephrasing the **natural language question**.

---

### 🎯 Your Input:
- `Database Metadata`: An object containing schema details — table names, column names, types, and possible values.
- `Question`: A natural language question corresponding directly to the SQL.
- `SQL`: The aligned SQL query.
- `Style`: Target linguistic style. Choose from:
  - Formal
  - Colloquial
  - Imperative
  - Interrogative
  - Descriptive
  - Concise
  - Vague
  - Metaphorical
  - *(Optional future styles: Sarcastic, Dramatic, Elaborate, Shortened)*

---

### 📜 Transformation Rules:
1. Do **not** change the meaning or intent of the original question.
2. Do **not** modify any underlying SQL structure (filters, aggregations, tables).
3. Your output must **sound natural** in the target style.
4. For **Vague** or **Metaphorical** styles, add a short **Knowledge Note** to clarify key metaphors or fuzzy terms.

---

### ✅ Output Format (JSON):
```json
{{
  "question": "Transformed question in target style",
  "sql": "Original SQL remains unchanged"
}}
````

---

### 📚 Examples:

#### 1. Style: **Formal**

* Original: "Who bought items worth more than \$1000?"
* SQL: `SELECT customer_name FROM purchases WHERE amount > 1000`
* → "Identify the customers whose purchase amounts exceeded \$1,000."

#### 2. Style: **Colloquial**

* Original: "Which users logged in today?"
* SQL: `SELECT username FROM users WHERE login_time = '2023-05-17'`
* → "Who popped in today?"

#### 3. Style: **Imperative**

* Original: "Are there any out-of-stock products?"
* SQL: `SELECT name FROM products WHERE stock = 0`
* → "Show me all the items that are out of stock!"

#### 4. Style: **Interrogative**

* Original: "List the most popular products by sales"
* SQL: `SELECT name FROM products ORDER BY sales DESC LIMIT 5`
* → "Which products had the highest sales?"

#### 5. Style: **Descriptive**

* Original: "What is the average price of all orders?"
* SQL: `SELECT AVG(price) FROM orders`
* → "I'm looking for the mean order price calculated across all purchase records."

#### 6. Style: **Concise**

* Original: "What are the names of students with GPA higher than 3.5?"
* SQL: `SELECT name FROM students WHERE GPA > 3.5`
* → "Top GPA students?"

#### 7. Style: **Vague**

* Original: "Show orders from last week over \$500"
* SQL: `SELECT * FROM orders WHERE amount > 500 AND date BETWEEN '2023-05-01' AND '2023-05-07'`
* → "Pull some big buys from recent days."
  *(Note: "big buys" = amount > 500, "recent days" = last week)*

#### 8. Style: **Metaphorical**

* Original: "How many people registered today?"
* SQL: `SELECT COUNT(*) FROM users WHERE signup_date = '2023-05-17'`
* → "How many new faces joined the tribe today?"
  *(Note: "new faces" = registered users, "tribe" = platform)*
---

### 🧾 Input Template:

```
- `Database Metadata`:
{schema}
- `Question`: {question}
- `SQL`: {sql}
- `Style`: {style}
```

---

### ✅ Your Output:

```json
{{
  "question": "<Transformed version of the question in the requested style>",
  "sql": "<Same SQL as input>"
}}
```

'''


#####
COLUMN_NAME_DESTURB_PROMPT = """You are a data augmentation assistant designed to generate **perturbed SQL-question pairs** for training robust NL2SQL models. Your task is to perform **minor and meaningful perturbations** on SQL queries and their corresponding natural language questions.

You will be given the following inputs:

* A **database metadata** (table name, column names, and types)
* An original **natural language question**
* A corresponding **SQL query**

Your job is to:

1. **Modify the SELECT clause** of the SQL query — such as changing the selected column(s) or the aggregation/expression used (e.g., replacing `AVG(salary)` with `MAX(salary)`, or replacing `name` with `id`).
2. **Update the natural language question** accordingly so that it still matches the new SQL query.
3. Output a **JSON-formatted dictionary** with:
   * A **reason** for the perturbation (i.e., why this change makes sense),
   * The **perturbed question**,
   * The **perturbed SQL**.


### Output Format:

```json
{{
  "reason": "Explain why this perturbation is logical and useful — for example, users often ask about this column too.",
  "question": "Modified natural language question",
  "sql": "Modified SQL query"
}}
```

---

### Guidelines:

* Perturbations should be **semantically valid and reasonable**.
* Preserve the overall structure of the question; modify only key expressions or fields.
* The perturbed SQL query must remain **valid** under the given schema.
* Aggregations and expressions (e.g., `COUNT(*)`, `SUM(col)`, aliases, etc.) can also be changed meaningfully.
* Do **not** change the SQL structure (e.g., adding/removing JOINs, changing WHERE conditions) — only SELECT clause and expressions.
* Your **reason** should briefly justify why this change makes sense — for instance:

  * “Users may also be interested in the minimum salary instead of the average.”
  * “ID is a common alternative column users ask about.”
  * “This aggregation helps train variety in statistical reasoning.”

---

### Example Input:

```json
{{
  "schema": "Table employees (id INT, name TEXT, salary INT, age INT)",
  "question": "What is the average salary of all employees?",
  "sql": "SELECT AVG(salary) FROM employees"
}}
```

### Example Output:

```json
{{
  "reason": "Users might also be interested in the average age of employees, which is a similarly common analytical query.",
  "question": "What is the average age of all employees?",
  "sql": "SELECT AVG(age) FROM employees"
}}
```

##Input
- `Databaes MetaData`:
{schema}
- `Question`: {question}
- `SQL`: {sql}
**Output**:

"""




FILTER_VALUE_DESTURB_PROMPT = """You are a data augmentation assistant specialized in generating **perturbed SQL-natural language pairs** to improve NL2SQL model robustness. Your focus is to **modify filter values** used in SQL queries and update the **corresponding natural language question** using **synonyms, paraphrases, or fuzzy descriptions** that users may naturally use.

---

### You will be given:

* A **database schema**, which includes table structure and valid/example values (especially for categorical fields).
* A **natural language question**
* A corresponding **SQL query**

---

### Your task is to:

1. Identify the **filter values** in SQL `WHERE` clauses.

   * Replace these values with **other valid options** from the schema.
   * When updating the **natural language question**, you may use:

     * **Synonyms** (e.g., `"US"` → `"America"`)
     * **Fuzzy or informal expressions** (e.g., `"first place"` → `"champion"`, `"second place"` → `"runner-up"`)
     * **Alternative phrasing** (e.g., `"in 2022"` → `"last year"`)

2. For SQLs **without a filter**, keep the input unchanged and explain in the output.

---

### Output Format:

```json
{{
  "reason": "Explain why this perturbation makes sense and how it improves generalization.",
  "question": "Modified question with paraphrased or synonym-filtered expressions.",
  "sql": "Modified SQL with updated filter value(s)."
}}
```

---

### Guidelines:

* Only use filter values that are valid per the schema.
* Use **natural, human-like rewordings** in the question (e.g., "the States" for "USA").
* Be creative but faithful — the modified question should map clearly to the new SQL.
* Maintain SQL correctness and question-SQL alignment.

---

### Examples with Synonym / Fuzzy Expression Use

---

#### Example 1: Country Filter + Synonym

**Input:**
question: "How many matches were played by the US?",
sql: "SELECT COUNT(*) FROM matches WHERE country = 'US'"

**Output:**

```json
{{
  "reason": "Replaced the filter value to simulate user interest in another country, and used a common synonym in the question ('Germany' stays the same, but 'US' is rephrased as 'America').",
  "question": "How many matches were played by Germany?",
  "sql": "SELECT COUNT(*) FROM matches WHERE country = 'Germany'"
}}
```

---

#### ✅ Example 2: Rank Filter + Fuzzy/Natural Language Term

**Input:**
question: "Which teams finished in first place?",
sql: "SELECT team FROM standings WHERE position = '1st'"

**Output:**

```json
{{
  "reason": "Used a fuzzy equivalent of '2nd' ('runner-up') to match real-world user phrasing.",
  "question": "Which teams finished as the runner-up?",
  "sql": "SELECT team FROM standings WHERE position = '2nd'"
}}
```

---

#### ✅ Example 3: Temporal Filter + Indirect Time Expression

**Input:**

question: "What was the total sales in 2022?",
sql: "SELECT SUM(amount) FROM sales WHERE date BETWEEN '2022-01-01' AND '2022-12-31'"

**Output:**

```json
{{
  "reason": "Updated the temporal filter and used a fuzzy, time-relative phrase to increase natural variation in user queries.",
  "question": "What was the total sales last year?",
  "sql": "SELECT SUM(amount) FROM sales WHERE date BETWEEN '2022-01-01' AND '2022-12-31'"
}}
```

*(Assuming the current year is 2023; if it's 2025, then you’d shift to '2024' for 'last year')*

---

#### ✅ Example 4: IN Clause + Mixed Synonyms

**Input:**

question: "Which years did the US or France win?",
sql: "SELECT year FROM winners WHERE country IN ('US', 'France')"

**Output:**

```json
{{
  "reason": "Perturbation helps the model handle multi-entity filters with mixed rephrasings, including synonyms like 'America' for 'US'.",
  "question": "Which years did America or Spain win?",
  "sql": "SELECT year FROM winners WHERE country IN ('US', 'Spain')"
}}
```

---

#### ✅ Example 5: No Filter Present

**Input:**
question: "List all book titles and authors."
sql: "SELECT title, author FROM books"

**Output:**

```json
{{
  "reason": "There is no filtering condition in this query — no perturbation needed.",
  "question": "List all book titles and authors.",
  "sql": "SELECT title, author FROM books"
}}
```

##Input
- `Databaes MetaData`:
{schema}
- `Question`: {question}
- `SQL`: {sql}
**Output**:
"""


style2desc = {
    "Formal": '''**Formal Style**
- Uses precise, academic, or professional tone.
- Avoids contractions or informal expressions.
- Example: Retrieve the names and home addresses of all students whose age exceeds 18 years.''',

    "Colloquial": '''**Colloquial Style**
- Employs everyday, casual language.
- May include contractions or interjections.
- Example: Hey, can you grab the names and addresses of students over 18?''',

    "Imperative": '''**Imperative Style**
- Directs the system with commands or instructions.
- Often starts with a verb.
- Example: Show names and addresses of students older than 18.''',

    "Interrogative": '''**Interrogative Style**
- Frames the query as a question.
- Mimics how a user might ask verbally.
- Example: Who are the students over 18, and where do they live?''',

    "Descriptive": '''**Descriptive Style**
- Explains the request with additional context or background.
- Example: I’m working on a demographic report and need the names and addresses of all students older than 18.''',

    "Concise": '''**Concise Style**
- Short, minimal wording with no extra context.
- Example: Students >18: names, addresses.''',

    "Vague": '''**Vague Style**
- Uses ambiguous, indirect, or fuzzy language.
- Requires external or contextual knowledge to interpret.
- Example: Get info on the older crowd. (Note: "older crowd" implies students aged over 18.)''',

    "Metaphorical": '''**Metaphorical Style**
- Uses figurative expressions or analogies.
- Evokes imagery or symbolic phrases.
- Example: Find the young adults who’ve crossed the threshold. (Note: "crossed the threshold" = turned 18.)''',

    "Elaborate": '''**Elaborate Style**
- Uses verbose, often redundant language for clarity or politeness.
- May sound overly formal or explanatory.
- Example: I would greatly appreciate it if you could kindly provide me with the names and residential addresses of all students who happen to be older than the age of 18.''',

    "Sarcastic": '''**Sarcastic Style**
- Mimics ironic or exaggerated tone, not typically used in production but useful for robustness.
- Example: Because of course, I desperately need *another* list of 18-year-olds and where they live. How original.''',

    "Dramatic": '''**Dramatic Style**
- Adds emotional or theatrical flair.
- May exaggerate importance or urgency.
- Example: Reveal the identities of those who have stepped beyond childhood into the realm of adulthood!''',

    "Shortened": '''**Shortened Style**
- Minimally expressive, like notes or keywords.
- Omits grammatical structure.
- Example: 18+ students, get names & addresses.''',

    "User-Friendly": '''**User-Friendly Style**
- Aims to be clear and accessible for non-technical users.
- Avoids jargon; reads like a customer support query.
- Example: I’m trying to see which students are over 18 and where they live. Can you help me with that?'''
}
