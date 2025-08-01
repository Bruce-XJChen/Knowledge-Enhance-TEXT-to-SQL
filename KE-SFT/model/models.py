from langchain_openai import ChatOpenAI
import time
import json 
import re 
import torch
import torch.nn as nn
from model.model_config import  *
from transformers import AutoConfig, RobertaModel,LongformerModel
from langchain.agents import load_tools
from langchain.agents import initialize_agent
from langchain.agents import AgentType

from concurrent.futures import ThreadPoolExecutor, as_completed
import time
from typing import List
import concurrent.futures
from tqdm import tqdm
import multiprocessing
import os
API_BASE = "https://api.wlai.vip/v1"





def call_llm(messages, model_name = DEFAULT_LLM_MODEL_NAME , api_key=DEFAULT_LLM_API_KEY, api_base=DEFAULT_LLM_API_BASE, max_tokens=5000, temperature=0.1):

    gpt = ChatOpenAI(
        temperature=temperature,
        model = model_name,
        openai_api_key = api_key,
        openai_api_base = api_base,
        max_tokens=max_tokens,
        request_timeout=180
        # extra_body={
        #     "user": "qth",
        #     "additional": "additional data"
        # }
    )

    for i in range(3):
        try:
            response = gpt.invoke(messages)
            # print("Intent response: ", response)
            output_message = response.content

            return output_message
        except Exception as e:
            if "error" in str(e).lower():
                gpt = ChatOpenAI(
                    temperature=0.1,
                    model=model_name,
                    openai_api_key="sk-YbYk4IlGz6du62b0GnTIqhthP2k7phOshlbGKBbQjr99Ze4E",
                    openai_api_base=api_base,
                    max_tokens=5000,
                    request_timeout=180
                    # extra_body={
                    #     "user": "qth",
                    #     "additional": "additional data"
                    # }
                )
            if i == 2:
                return str(e)
            time.sleep(3)
            continue


def llm_worker(k, messages, model_name, api_key, api_base):
    result_queue = multiprocessing.Queue()

    def target():
        result = call_llm(messages, model_name, api_key, api_base)
        result_queue.put({"id": k, "result": result})

    p = multiprocessing.Process(target=target)
    p.start()
    p.join(360)  # 等待120秒

    if p.is_alive():
        p.terminate()
        p.join()
        print(f"超时错误")
        return {"id": k, "result": "Error: Timeout"}
    else:
        if not result_queue.empty():
            return result_queue.get()
        else:
            return {{"id": k, "result": "Error: No result"}}


def call_llm_concurrent(messages_list: List[List[dict]], model_name=DEFAULT_LLM_MODEL_NAME, api_key=DEFAULT_LLM_API_KEY, api_base=DEFAULT_LLM_API_BASE):
    """
    Call LLM concurrently for a list of message inputs.

    Args:
        messages_list (List[List[dict]]): A list of message lists to be processed.
        model_name (str): The model name to use.
        api_key (str): The API key for the LLM service.
        api_base (str): The API base URL for the LLM service.

    Returns:
        List[str]: A list of responses corresponding to the input messages.
    """
    responses = []
    res_list = []
    with ThreadPoolExecutor(max_workers=30) as executor:
        future_to_message = [executor.submit(llm_worker, k, messages, model_name, api_key, api_base) for k, messages in enumerate(messages_list)]
        for future in tqdm(as_completed(future_to_message), total=len(future_to_message), desc="Processing  LLM API Messages"):
            result = future.result()
            res_list.append(result)

            ### sorted res_list by key
        res_list = sorted(res_list, key=lambda x: x['id'])
        res_value = []
        ### remove key from res_list
        for i in range(len(res_list)):
            res_value.append(res_list[i]['result'])
        return res_value




def call_llm_with_boswer(messages, model_name = DEFAULT_LLM_API_BASE , api_key=DEFAULT_LLM_API_BASE, api_base=DEFAULT_LLM_API_BASE):
    llm = ChatOpenAI(
        temperature=0.9,
        model=model_name,
        openai_api_key=api_key,
        openai_api_base=api_base,
        max_tokens=10000,
        request_timeout=180
    )

    # 加载 OpenAI 模型
    # llm = OpenAI(temperature=0,max_tokens=2048)

    # 加载 serpapi 工具
    tools = load_tools(["serpapi"])

    # 工具加载后都需要初始化，verbose 参数为 True，会打印全部的执行详情
    agent = initialize_agent(tools, llm, agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION, verbose=True)

    # 运行 agent


    for i in range(3):
        try:
            response = agent.run(messages)
            # print("Intent response: ", response)
            return response
        except Exception as e:
            if i == 2:
                return str(e)
            time.sleep(1)
            continue


def parse_to_json(json_str,try_num=0, ):
    # os.environ["http_proxy"] = "http://172.31.72.35:7890"
    # os.environ["https_proxy"] = "http://172.31.72.35:7890"
    # 辅助获取json的函数
    if try_num >3:
        return 'json格式错误'
    json_str = json_str.replace('：', ':')
    try:
        all_json = re.findall('```json(.*?)```', json_str, re.DOTALL)
        if all_json:
            try:
                return eval(all_json[-1])
            except:
                return json.loads(all_json[-1])

        if '```json' in json_str:
            json_str = json_str.replace('```json', '')
        json_str = json_str.replace('```', '')
        try:
            # os.environ["http_proxy"] = ""
            # os.environ["https_proxy"] = ""
            return eval(json_str)
        except:
            # os.environ["http_proxy"] = ""
            # os.environ["https_proxy"] = ""
            return json.loads(json_str)
    except Exception as e:
        # import traceback
        # print("Json parse error:\n ", json_str)
        # # traceback.print_exc()
        # ### Eneter error info
        # error_info = str(e)
        # text = call_llm(f"现有json格式解析输出报错信息如下: {error_info} 输出以下内容的json部分并修复成正确格式备注仅仅输出最后的json内容使用```json```包住: ```json{json_str}```")
        # try_num +=1
        # return parse_to_json(text, try_num)
        return {}



def extract_sql(text):
    lines = text.splitlines()
    in_sql = False
    sql_lines = []

    for line in lines:
        if ("```sql" in line or "'''sql" in line) and not in_sql:
            in_sql = True
            continue
        if in_sql and (line.strip() == "```" or line.strip() == "'''"):
            break
        if in_sql:
            sql_lines.append(line)

    return "\n".join(sql_lines).strip()




def parse_to_sql(json_str):
    try:

        json_str = json_str.replace('：', ':')
        sql = extract_sql(json_str)
        return sql
    except Exception as e:
        return " "



def add_history(messages, ai, hunman):
    messages.append(
         {
              "role": "assistant", 
              "content": [
                  {
                      "type": "text",
                      "text": ai

                  }
              ]}
    )

    ### 继续提问
    ### 多表的业务场景描述
    messages.append(
         {
              "role": "user", 
              "content": [
                  {
                      "type": "text",
                      "text": hunman
                  }
              ]}
    )
    return messages





class SchemaItemClassifier(nn.Module):
    def __init__(self, model_name_or_path, mode):
        super(SchemaItemClassifier, self).__init__()
        if mode in ["eval", "test"]:
            # load config
            config = AutoConfig.from_pretrained(model_name_or_path)
            # randomly initialize model's parameters according to the config
            self.plm_encoder = RobertaModel(config)
        elif mode == "train":
            self.plm_encoder = RobertaModel.from_pretrained(model_name_or_path)
        else:
            raise ValueError()

        self.plm_hidden_size = self.plm_encoder.config.hidden_size

        # column cls head
        self.column_info_cls_head_linear1 = nn.Linear(self.plm_hidden_size, 256)
        self.column_info_cls_head_linear2 = nn.Linear(256, 2)
        
        # column bi-lstm layer
        self.column_info_bilstm = nn.LSTM(
            input_size = self.plm_hidden_size,
            hidden_size = int(self.plm_hidden_size/2),
            num_layers = 2,
            dropout = 0,
            bidirectional = True
        )

        # linear layer after column bi-lstm layer
        self.column_info_linear_after_pooling = nn.Linear(self.plm_hidden_size, self.plm_hidden_size)

        # table cls head
        self.table_name_cls_head_linear1 = nn.Linear(self.plm_hidden_size, 256)
        self.table_name_cls_head_linear2 = nn.Linear(256, 2)
        
        # table bi-lstm pooling layer
        self.table_name_bilstm = nn.LSTM(
            input_size = self.plm_hidden_size,
            hidden_size = int(self.plm_hidden_size/2),
            num_layers = 2,
            dropout = 0,
            bidirectional = True
        )
        # linear layer after table bi-lstm layer
        self.table_name_linear_after_pooling = nn.Linear(self.plm_hidden_size, self.plm_hidden_size)

        # activation function
        self.leakyrelu = nn.LeakyReLU()
        self.tanh = nn.Tanh()

        # table-column cross-attention layer
        self.table_column_cross_attention_layer = nn.MultiheadAttention(embed_dim = self.plm_hidden_size, num_heads = 8)

        # dropout function, p=0.2 means randomly set 20% neurons to 0
        self.dropout = nn.Dropout(p = 0.2)
    
    def table_column_cross_attention(
        self,
        table_name_embeddings_in_one_db, 
        column_info_embeddings_in_one_db, 
        column_number_in_each_table
    ):
        table_num = table_name_embeddings_in_one_db.shape[0]
        table_name_embedding_attn_list = []
        for table_id in range(table_num):
            table_name_embedding = table_name_embeddings_in_one_db[[table_id], :]
            column_info_embeddings_in_one_table = column_info_embeddings_in_one_db[
                sum(column_number_in_each_table[:table_id]) : sum(column_number_in_each_table[:table_id+1]), :]
            
            table_name_embedding_attn, _ = self.table_column_cross_attention_layer(
                table_name_embedding,
                column_info_embeddings_in_one_table,
                column_info_embeddings_in_one_table
            )

            table_name_embedding_attn_list.append(table_name_embedding_attn)
        
        # residual connection
        table_name_embeddings_in_one_db = table_name_embeddings_in_one_db + torch.cat(table_name_embedding_attn_list, dim = 0)
        # row-wise L2 norm
        table_name_embeddings_in_one_db = torch.nn.functional.normalize(table_name_embeddings_in_one_db, p=2.0, dim=1)

        return table_name_embeddings_in_one_db

    def table_column_cls(
        self,
        encoder_input_ids,
        encoder_input_attention_mask,
        batch_aligned_column_info_ids,
        batch_aligned_table_name_ids,
        batch_column_number_in_each_table
    ):
        batch_size = encoder_input_ids.shape[0]
        
        encoder_output = self.plm_encoder(
            input_ids = encoder_input_ids,
            attention_mask = encoder_input_attention_mask,
            return_dict = True
        ) # encoder_output["last_hidden_state"].shape = (batch_size x seq_length x hidden_size)

        batch_table_name_cls_logits, batch_column_info_cls_logits = [], []

        # handle each data in current batch
        for batch_id in range(batch_size):
            column_number_in_each_table = batch_column_number_in_each_table[batch_id]
            sequence_embeddings = encoder_output["last_hidden_state"][batch_id, :, :] # (seq_length x hidden_size)

            # obtain table ids for each table
            aligned_table_name_ids = batch_aligned_table_name_ids[batch_id]
            # obtain column ids for each column
            aligned_column_info_ids = batch_aligned_column_info_ids[batch_id]

            table_name_embedding_list, column_info_embedding_list = [], []

            # obtain table embedding via bi-lstm pooling + a non-linear layer
            for table_name_ids in aligned_table_name_ids:
                table_name_embeddings = sequence_embeddings[table_name_ids, :]
                
                # BiLSTM pooling
                output_t, (hidden_state_t, cell_state_t) = self.table_name_bilstm(table_name_embeddings)
                table_name_embedding = hidden_state_t[-2:, :].view(1, self.plm_hidden_size)
                table_name_embedding_list.append(table_name_embedding)
            table_name_embeddings_in_one_db = torch.cat(table_name_embedding_list, dim = 0)
            # non-linear mlp layer
            table_name_embeddings_in_one_db = self.leakyrelu(self.table_name_linear_after_pooling(table_name_embeddings_in_one_db))
            
            # obtain column embedding via bi-lstm pooling + a non-linear layer
            for column_info_ids in aligned_column_info_ids:
                column_info_embeddings = sequence_embeddings[column_info_ids, :]
                
                # BiLSTM pooling
                output_c, (hidden_state_c, cell_state_c) = self.column_info_bilstm(column_info_embeddings)
                column_info_embedding = hidden_state_c[-2:, :].view(1, self.plm_hidden_size)
                column_info_embedding_list.append(column_info_embedding)
            column_info_embeddings_in_one_db = torch.cat(column_info_embedding_list, dim = 0)
            # non-linear mlp layer
            column_info_embeddings_in_one_db = self.leakyrelu(self.column_info_linear_after_pooling(column_info_embeddings_in_one_db))

            # table-column (tc) cross-attention
            table_name_embeddings_in_one_db = self.table_column_cross_attention(
                table_name_embeddings_in_one_db, 
                column_info_embeddings_in_one_db, 
                column_number_in_each_table
            )
            
            # calculate table 0-1 logits
            table_name_embeddings_in_one_db = self.table_name_cls_head_linear1(table_name_embeddings_in_one_db)
            table_name_embeddings_in_one_db = self.dropout(self.leakyrelu(table_name_embeddings_in_one_db))
            table_name_cls_logits = self.table_name_cls_head_linear2(table_name_embeddings_in_one_db)

            # calculate column 0-1 logits
            column_info_embeddings_in_one_db = self.column_info_cls_head_linear1(column_info_embeddings_in_one_db)
            column_info_embeddings_in_one_db = self.dropout(self.leakyrelu(column_info_embeddings_in_one_db))
            column_info_cls_logits = self.column_info_cls_head_linear2(column_info_embeddings_in_one_db)

            batch_table_name_cls_logits.append(table_name_cls_logits)
            batch_column_info_cls_logits.append(column_info_cls_logits)

        return batch_table_name_cls_logits, batch_column_info_cls_logits

    def forward(
        self,
        encoder_input_ids,
        encoder_attention_mask,
        batch_aligned_column_info_ids,
        batch_aligned_table_name_ids,
        batch_column_number_in_each_table,
    ):  
        batch_table_name_cls_logits, batch_column_info_cls_logits \
            = self.table_column_cls(
                encoder_input_ids,
                encoder_attention_mask,
                batch_aligned_column_info_ids,
                batch_aligned_table_name_ids,
                batch_column_number_in_each_table
        )

        return {
            "batch_table_name_cls_logits" : batch_table_name_cls_logits, 
            "batch_column_info_cls_logits": batch_column_info_cls_logits
        }



class SchemaItemLongClassifier(nn.Module):
    """
    A classifier to determine the relevance of schema items (tables and columns) to a given question.
    This version uses Longformer as the base encoder to handle long input sequences,
    which is common when serializing a database schema with a question.
    """

    def __init__(self, model_name_or_path: str, mode):
        """
        Args:
            model_name_or_path (str): The name or path of the pre-trained Longformer model,
                                      e.g., "allenai/longformer-base-4096".
        """
        super(SchemaItemLongClassifier, self).__init__()

        # 2. 简化模型加载逻辑并替换为 LongformerModel
        # NOTE: The original 'mode' parameter (train/eval/test) has been removed for simplification.
        # The standard practice is to always load the pre-trained model for fine-tuning.
        # The model name should now point to a Longformer model.
        if  mode in ["eval", "test"]:
            # load config
            config = AutoConfig.from_pretrained(model_name_or_path)
            # randomly initialize model's parameters according to the config
            self.plm_encoder = LongformerModel(config)
        elif mode == "train":
            self.plm_encoder = LongformerModel.from_pretrained(model_name_or_path)

        # self.plm_encoder = LongformerModel.from_pretrained(model_name_or_path)

        # 3. 后续所有层的维度将自动适应 Longformer 的 hidden_size
        self.plm_hidden_size = self.plm_encoder.config.hidden_size

        # --- Column processing layers ---
        self.column_info_bilstm = nn.LSTM(
            input_size=self.plm_hidden_size,
            hidden_size=self.plm_hidden_size // 2,
            num_layers=2,
            bidirectional=True,
            batch_first=True  # It's good practice to set batch_first=True
        )
        self.column_info_linear_after_pooling = nn.Linear(self.plm_hidden_size, self.plm_hidden_size)
        self.column_info_cls_head = nn.Sequential(
            nn.Linear(self.plm_hidden_size, 256),
            nn.LeakyReLU(),
            nn.Dropout(p=0.2),
            nn.Linear(256, 2)
        )

        # --- Table processing layers ---
        self.table_name_bilstm = nn.LSTM(
            input_size=self.plm_hidden_size,
            hidden_size=self.plm_hidden_size // 2,
            num_layers=2,
            bidirectional=True,
            batch_first=True  # It's good practice to set batch_first=True
        )
        self.table_name_linear_after_pooling = nn.Linear(self.plm_hidden_size, self.plm_hidden_size)
        self.table_name_cls_head = nn.Sequential(
            nn.Linear(self.plm_hidden_size, 256),
            nn.LeakyReLU(),
            nn.Dropout(p=0.2),
            nn.Linear(256, 2)
        )

        # --- Interaction and utility layers ---
        self.table_column_cross_attention_layer = nn.MultiheadAttention(
            embed_dim=self.plm_hidden_size,
            num_heads=8,
            batch_first=True  # Set batch_first=True for consistency
        )
        self.leakyrelu = nn.LeakyReLU()

    def table_column_cross_attention(
            self,
            table_name_embeddings_in_one_db,
            column_info_embeddings_in_one_db,
            column_number_in_each_table
    ):
        table_num = table_name_embeddings_in_one_db.shape[0]
        # Reshape for MultiheadAttention: (batch, seq_len, embed_dim) -> (1, num_tables, hidden_size)
        table_embeddings_q = table_name_embeddings_in_one_db.unsqueeze(0)

        # Prepare column embeddings as key/value for each table
        attended_tables_list = []
        for i in range(table_num):
            # Query for the current table
            current_table_q = table_embeddings_q[:, i:i + 1, :]

            # Key and Value are the columns belonging to this table
            start_idx = sum(column_number_in_each_table[:i])
            end_idx = start_idx + column_number_in_each_table[i]
            columns_for_table_kv = column_info_embeddings_in_one_db[start_idx:end_idx, :].unsqueeze(0)

            # Perform cross-attention
            attended_table, _ = self.table_column_cross_attention_layer(
                query=current_table_q,
                key=columns_for_table_kv,
                value=columns_for_table_kv
            )
            attended_tables_list.append(attended_table)

        # Concatenate attended table embeddings
        attended_tables = torch.cat(attended_tables_list, dim=1).squeeze(0)

        # Residual connection and Layer Normalization (more stable than L2 norm)
        # Using LayerNorm is generally more common and stable than manual L2 normalization here.
        # Let's assume we add a LayerNorm layer for this.
        # For simplicity, I'll stick to the original residual connection.
        table_name_embeddings_in_one_db = table_name_embeddings_in_one_db + attended_tables

        return table_name_embeddings_in_one_db

    def forward(
            self,
            encoder_input_ids,
            encoder_attention_mask,
            batch_aligned_column_info_ids,
            batch_aligned_table_name_ids,
            batch_column_number_in_each_table,
    ):
        batch_size = encoder_input_ids.shape[0]

        # Get embeddings from the Longformer encoder
        encoder_output = self.plm_encoder(
            input_ids=encoder_input_ids,
            attention_mask=encoder_attention_mask,
            return_dict=True
        ).last_hidden_state

        batch_table_name_cls_logits, batch_column_info_cls_logits = [], []

        # Process each item in the batch
        for i in range(batch_size):
            sequence_embeddings = encoder_output[i]  # (seq_length, hidden_size)
            column_number_in_each_table = batch_column_number_in_each_table[i]

            # --- Extract and pool table embeddings ---
            table_embeddings_list = []
            for table_ids in batch_aligned_table_name_ids[i]:
                # Gather embeddings for the current table name
                table_name_embeddings = sequence_embeddings[table_ids]
                # BiLSTM pooling
                _, (h_n, _) = self.table_name_bilstm(table_name_embeddings.unsqueeze(0))
                # Concatenate hidden states of the last layer
                table_embedding = h_n[-2:].permute(1, 0, 2).reshape(1, self.plm_hidden_size)
                table_embeddings_list.append(table_embedding)

            table_embeddings_in_db = torch.cat(table_embeddings_list, dim=0)
            table_embeddings_in_db = self.leakyrelu(self.table_name_linear_after_pooling(table_embeddings_in_db))

            # --- Extract and pool column embeddings ---
            column_embeddings_list = []
            for col_ids in batch_aligned_column_info_ids[i]:
                column_embeddings = sequence_embeddings[col_ids]
                _, (h_n, _) = self.column_info_bilstm(column_embeddings.unsqueeze(0))
                column_embedding = h_n[-2:].permute(1, 0, 2).reshape(1, self.plm_hidden_size)
                column_embeddings_list.append(column_embedding)

            column_embeddings_in_db = torch.cat(column_embeddings_list, dim=0)
            column_embeddings_in_db = self.leakyrelu(self.column_info_linear_after_pooling(column_embeddings_in_db))

            # --- Table-Column Interaction ---
            table_embeddings_attended = self.table_column_cross_attention(
                table_embeddings_in_db,
                column_embeddings_in_db,
                column_number_in_each_table
            )

            # --- Classification Heads ---
            table_logits = self.table_name_cls_head(table_embeddings_attended)
            column_logits = self.column_info_cls_head(column_embeddings_in_db)

            batch_table_name_cls_logits.append(table_logits)
            batch_column_info_cls_logits.append(column_logits)

        return {
            "batch_table_name_cls_logits": batch_table_name_cls_logits,
            "batch_column_info_cls_logits": batch_column_info_cls_logits
        }