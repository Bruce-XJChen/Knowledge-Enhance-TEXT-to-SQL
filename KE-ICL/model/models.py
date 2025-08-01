from langchain_openai import ChatOpenAI
import time
import json
import re
import torch
import torch.nn as nn
from model.model_config import *
from transformers import AutoConfig, RobertaModel
from langchain.agents import load_tools
from langchain.agents import initialize_agent
from langchain.agents import AgentType
from langchain.agents import tool
from datetime import date
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
from typing import List
import concurrent.futures
from tqdm import tqdm
import multiprocessing
import os


def call_llm(messages, model_name=DEFAULT_LLM_MODEL_NAME, api_key=DEFAULT_LLM_API_KEY, api_base=DEFAULT_LLM_API_BASE,
             max_tokens=5000, temperature=0.8):
    #
    # print(api_base)
    # print(api_key)
    gpt = ChatOpenAI(
        temperature=temperature,
        model=model_name,
        openai_api_key=api_key,
        openai_api_base=api_base,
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


def call_llm_concurrent(messages_list: List[List[dict]], model_name=DEFAULT_LLM_MODEL_NAME, api_key=DEFAULT_LLM_API_KEY,
                        api_base=DEFAULT_LLM_API_BASE):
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
        future_to_message = [executor.submit(llm_worker, k, messages, model_name, api_key, api_base) for k, messages in
                             enumerate(messages_list)]
        for future in tqdm(as_completed(future_to_message), total=len(future_to_message),
                           desc="Processing  LLM API Messages"):
            result = future.result()
            res_list.append(result)

            ### sorted res_list by key
        res_list = sorted(res_list, key=lambda x: x['id'])
        res_value = []
        ### remove key from res_list
        for i in range(len(res_list)):
            res_value.append(res_list[i]['result'])
        return res_value


def call_llm_with_boswer(messages, model_name=DEFAULT_LLM_API_BASE, api_key=DEFAULT_LLM_API_BASE,
                         api_base=DEFAULT_LLM_API_BASE):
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


def parse_to_json(json_str, try_num=0, ):
    # os.environ["http_proxy"] = "http://172.31.72.35:7890"
    # os.environ["https_proxy"] = "http://172.31.72.35:7890"
    # 辅助获取json的函数
    if try_num > 3:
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


def parse_to_sql(json_str):
    json_str = json_str.replace('：', ':')
    all_sql = re.findall('```sql(.*?)```', json_str, re.DOTALL)
    print(all_sql)
    try:
        if all_sql:
            try:
                return eval(all_sql[0])
            except:
                return all_sql[0]
        else:
            return " "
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
            input_size=self.plm_hidden_size,
            hidden_size=int(self.plm_hidden_size / 2),
            num_layers=2,
            dropout=0,
            bidirectional=True
        )

        # linear layer after column bi-lstm layer
        self.column_info_linear_after_pooling = nn.Linear(self.plm_hidden_size, self.plm_hidden_size)

        # table cls head
        self.table_name_cls_head_linear1 = nn.Linear(self.plm_hidden_size, 256)
        self.table_name_cls_head_linear2 = nn.Linear(256, 2)

        # table bi-lstm pooling layer
        self.table_name_bilstm = nn.LSTM(
            input_size=self.plm_hidden_size,
            hidden_size=int(self.plm_hidden_size / 2),
            num_layers=2,
            dropout=0,
            bidirectional=True
        )
        # linear layer after table bi-lstm layer
        self.table_name_linear_after_pooling = nn.Linear(self.plm_hidden_size, self.plm_hidden_size)

        # activation function
        self.leakyrelu = nn.LeakyReLU()
        self.tanh = nn.Tanh()

        # table-column cross-attention layer
        self.table_column_cross_attention_layer = nn.MultiheadAttention(embed_dim=self.plm_hidden_size, num_heads=8)

        # dropout function, p=0.2 means randomly set 20% neurons to 0
        self.dropout = nn.Dropout(p=0.2)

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
                                                  sum(column_number_in_each_table[:table_id]): sum(
                                                      column_number_in_each_table[:table_id + 1]), :]

            table_name_embedding_attn, _ = self.table_column_cross_attention_layer(
                table_name_embedding,
                column_info_embeddings_in_one_table,
                column_info_embeddings_in_one_table
            )

            table_name_embedding_attn_list.append(table_name_embedding_attn)

        # residual connection
        table_name_embeddings_in_one_db = table_name_embeddings_in_one_db + torch.cat(table_name_embedding_attn_list,
                                                                                      dim=0)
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
            input_ids=encoder_input_ids,
            attention_mask=encoder_input_attention_mask,
            return_dict=True
        )  # encoder_output["last_hidden_state"].shape = (batch_size x seq_length x hidden_size)

        batch_table_name_cls_logits, batch_column_info_cls_logits = [], []

        # handle each data in current batch
        for batch_id in range(batch_size):
            column_number_in_each_table = batch_column_number_in_each_table[batch_id]
            sequence_embeddings = encoder_output["last_hidden_state"][batch_id, :, :]  # (seq_length x hidden_size)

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
            table_name_embeddings_in_one_db = torch.cat(table_name_embedding_list, dim=0)
            # non-linear mlp layer
            table_name_embeddings_in_one_db = self.leakyrelu(
                self.table_name_linear_after_pooling(table_name_embeddings_in_one_db))

            # obtain column embedding via bi-lstm pooling + a non-linear layer
            for column_info_ids in aligned_column_info_ids:
                column_info_embeddings = sequence_embeddings[column_info_ids, :]

                # BiLSTM pooling
                output_c, (hidden_state_c, cell_state_c) = self.column_info_bilstm(column_info_embeddings)
                column_info_embedding = hidden_state_c[-2:, :].view(1, self.plm_hidden_size)
                column_info_embedding_list.append(column_info_embedding)
            column_info_embeddings_in_one_db = torch.cat(column_info_embedding_list, dim=0)
            # non-linear mlp layer
            column_info_embeddings_in_one_db = self.leakyrelu(
                self.column_info_linear_after_pooling(column_info_embeddings_in_one_db))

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
            "batch_table_name_cls_logits": batch_table_name_cls_logits,
            "batch_column_info_cls_logits": batch_column_info_cls_logits
        }