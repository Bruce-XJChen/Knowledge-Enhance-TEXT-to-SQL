
import os
import sqlite3
import json
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from concurrent.futures import ProcessPoolExecutor, TimeoutError
import signal
from tqdm import tqdm

# Set up argument parser
parser = argparse.ArgumentParser(
    description="Process SQL queries and vote on results using SQLite databases.",
    formatter_class=argparse.ArgumentDefaultsHelpFormatter
)
parser.add_argument(
    "--db-root",
    required=True,
    help="Root directory containing SQLite database files."
)
parser.add_argument(
    "--sample-file",
    required=True,
    help="Path to the JSON file containing sampling data."
)
parser.add_argument(
    "--output-path",
    required=True,
    help="Path where the output JSON file with results will be saved."
)
args = parser.parse_args()

# Assign arguments to variables
DB_ROOT = args.db_root
SAMPLE_FILE_PATH = args.sample_file
output_path = args.output_path

# Validate input paths
if not os.path.exists(DB_ROOT):
    print(f"Error: DB_ROOT directory '{DB_ROOT}' does not exist")
    exit(1)
if not os.path.exists(SAMPLE_FILE_PATH):
    print(f"Error: SAMPLE_FILE_PATH '{SAMPLE_FILE_PATH}' does not exist")
    exit(1)

# Load sampling data
try:
    with open(SAMPLE_FILE_PATH, "r") as f:
        sampling_data = json.load(f)
except Exception as e:
    print(f"Error loading SAMPLE_FILE_PATH: {e}")
    exit(1)

# Timeout exception class and handler
class TimeoutException(Exception):
    pass

def handler(signum, frame):
    raise TimeoutException()

signal.signal(signal.SIGALRM, handler)

# Restrict SQL execution time & get top 5 results
def execute_sql_with_timeout(db_path, sql, timeout=180):
    try:
        signal.alarm(timeout)
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(sql)
            result = cursor.fetchmany(5)
        signal.alarm(0)
        return tuple(result)
    except Exception as e:
        # print(f"[SQL ERROR] DB: {db_path}, SQL: {sql}\n -> {e}")
        return None

# Process a single item for voting
def process_item(item):
    id_ = item["id"]
    db_name = item["db_name"]
    db_path = os.path.join(DB_ROOT, db_name, f"{db_name}.sqlite")

    sqls = item["sqls"]
    result_to_sqls = defaultdict(list)

    for sql in sqls:
        result = execute_sql_with_timeout(db_path, sql)
        if result is not None:
            result_to_sqls[result].append(sql)

    if not result_to_sqls:
        return str(id_), "FAILED"

    best_group = max(result_to_sqls.values(), key=len)
    chosen_sql = best_group[0]
    return str(id_), f"{chosen_sql}\t----- bird -----\t{db_name}"


def process_with_timeout(item, timeout=30):
    with ProcessPoolExecutor(max_workers=1) as executor:
        future = executor.submit(process_item, item)
        return future.result(timeout=timeout)

final_results = {}
try:
    with ProcessPoolExecutor(max_workers=10) as executor:
        future_to_id = {executor.submit(process_with_timeout, item): item["id"] for item in sampling_data}
        for future in tqdm(as_completed(future_to_id), total=len(future_to_id), desc="Processing items"):
            try:
                id_, result = future.result(timeout=60)
                final_results[id_] = result
            except TimeoutError:
                final_results[str(future_to_id[future])] = "FAILED (Timeout)"
except Exception as e:
    print(f"Error during processing: {e}")
    exit(1)


### sorted final_results by key
final_results = dict(sorted(final_results.items(), key=lambda x: int(x[0])))
# Save results
try:
    with open(output_path, "w") as f:
        json.dump(final_results, f, indent=2)
except Exception as e:
    print(f"Error saving results to '{output_path}': {e}")
    exit(1)

print(f"Results saved to {output_path}")