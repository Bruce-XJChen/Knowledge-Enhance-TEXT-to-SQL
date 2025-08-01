import sqlite3
import time
import multiprocessing
import time
import signal
import psutil
import os
import concurrent.futures
# 连接到 SQLite 数据库
def get_connection(db_path):
    try:
        connection = sqlite3.connect(db_path)
        return connection
    except Exception as e:
        print(f"Error connecting to SQLite database: {e}")
        return None

# 获取每个表的数据行数
def get_table_row_counts(db):

    conn = sqlite3.connect(db)
    cursor = conn.cursor()

    try:
        # 获取所有表的名称
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()

        # 查询每个表的行数
        table_row_counts = {}
        for table in tables:
            print(table)
            table_name = table[0]
            escaped_table_name = f'`{table_name}`'
            cursor.execute(f"SELECT COUNT(*) FROM {escaped_table_name}")
            row_count = cursor.fetchone()[0]
            table_row_counts[table_name.lower()] = row_count

        return table_row_counts

    except Exception as e:
        print(f"Error querying tables: {e}")
        return None

    finally:
        cursor.close()

def get_unique_column_values(db, table_name, column_name, unique_num):
    conn = sqlite3.connect(db)
    cursor = conn.cursor()
    ###
    try:
        cursor.execute(f"SELECT DISTINCT `{column_name}` FROM `{table_name}` LIMIT {unique_num}")
        unique_values = cursor.fetchall()
        ###convert to list
        unique_values = [value[0] for value in unique_values]
        return unique_values
    except Exception as e:
        print(f"Error querying tables: {e}")
        return []

# def excute_sql(db, sql):
#     # 执行成功返回 执行结果 + 执行结果前三行
#     # 执行失败 返回 0 + 错误信息
#     # print(sql)
#     conn = sqlite3.connect(db)
#     cursor = conn.cursor()
#     try:
#         start_time = time.time()
#         cursor.execute(sql)
#         end_time = time.time()
#         run_time = end_time - start_time
#         result = cursor.fetchall()
#         execute_result = "Row length: {}".format(len(result)) + "\n"
#         column_names = [description[0] for description in cursor.description]
#         max_len = min(len(result), 3)
#         execute_result += "|".join(column_names) + "\n"
#         for row in result[:max_len]:
#             execute_result += "|".join([str(item) for item in row]) + "\n"
#         return result, execute_result, run_time
#     except Exception as e:
#         # 如果执行失败，则保存报错信息到 data["execute"]
#         execute_result = "sql execute fail" + "\n"
#         execute_result += str(e)
#         return [], execute_result, 0


def excute_sql(db, sql):
    conn = None
    try:
        conn = sqlite3.connect(db)
        cursor = conn.cursor()
        start_time = time.time()
        cursor.execute(sql)
        end_time = time.time()
        run_time = end_time - start_time
        result = cursor.fetchall()
        execute_result = "Row length: {}".format(len(result)) + "\n"
        column_names = [description[0] for description in cursor.description]
        max_len = min(len(result), 3)
        execute_result += "|".join(column_names) + "\n"
        for row in result[:max_len]:
            execute_result += "|".join([str(item) for item in row]) + "\n"
        return result, execute_result, run_time
    except Exception as e:
        execute_result = "sql execute fail" + "\n"
        execute_result += str(e)
        return [], execute_result, 300
    finally:
        if conn:
            conn.close()

def sql_worker(db, k, sql):
    try:
        result = excute_sql(db, sql)
        return {"id": k, "result": result}
    except Exception as e:
        return {"id": k, "result": ([], f"sql execute fail: {str(e)}", 300)}

def kill_child_processes():
    current_pid = os.getpid()
    for proc in psutil.process_iter():
        try:
            if proc.ppid() == current_pid:  # 找到当前进程的子进程
                proc.kill()  # 强制终止子进程
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass

def excute_sql_parrallel(db, sqls, batch_size=50, batch_timeout=150):
    res_list = []
    total_tasks = len(sqls)
    max_workers = min(30, batch_size)  # 根据 batch_size 动态调整 max_workers
    max_workers = min(max_workers, total_tasks)  # 确保最大工作进程数不超过任务总数
    # print("max possible time", len(sqls)/batch_size * 6)
    with concurrent.futures.ProcessPoolExecutor(max_workers=max_workers) as executor:
        for i in range(0, total_tasks, batch_size):
            # 防止越界
            batch_sqls = sqls[i:min(i + batch_size, total_tasks)]
            futures = {
                executor.submit(sql_worker, db, k, sql): (k, sql)
                for k, sql in enumerate(batch_sqls, start=i)
            }
            start_time = time.time()

            # 等待 batch 完成或超时
            done, not_done = concurrent.futures.wait(
                futures.keys(), timeout=batch_timeout
            )

            # 处理已完成的任务
            print("Lenght of done task",len(done))
            for future in done:
                try:
                    result = future.result()
                    res_list.append(result)
                except Exception as e:
                    k, sql = futures[future]
                    # print(f"任务 {k} 出错: {str(e)}")
                    res_list.append({"id": k, "result": ([], f"sql execute fail: {str(e)}", 300)})

            # 处理未完成的任务（超时）
            if not_done:
                print(f"Batch {i // batch_size + 1} 超时，强制终止未完成的任务")
                for future in not_done:
                    k, sql = futures[future]
                    # print(f"任务 {k} 超时")
                    res_list.append({"id": k, "result": ([], "sql execute fail Timeout", 300)})
                    future.cancel()  # 取消任务
            # 打印当前 batch 的运行时间
            batch_run_time = time.time() - start_time
            print(f"Batch {i // batch_size + 1} 运行时间: {batch_run_time:.2f} 秒")

            # 强制终止子进程
            kill_child_processes()
            executor.shutdown(wait=False, cancel_futures=True)
            break


    res_list =  sorted(res_list, key=lambda x: x['id'])
    res_value = []
    ### remove key from res_list
    for i in range(len(res_list)):
        res_value.append(res_list[i]['result'])
    return res_value