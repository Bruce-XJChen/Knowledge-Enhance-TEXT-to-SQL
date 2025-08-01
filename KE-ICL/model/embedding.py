from transformers import AutoTokenizer, AutoModel
import torch
from sklearn.metrics.pairwise import cosine_similarity


def get_query_embedding(sql_query, tokenizer, model, device):
    inputs = tokenizer(sql_query, return_tensors="pt", truncation=True, padding=True).to(device)
    with torch.no_grad():
        outputs = model(**inputs)
    # 获取句子级别的嵌入，通常是 [CLS] 向量
    embedding = outputs.last_hidden_state[:, 0, :]
    if device != 'cpu':
        embedding = embedding.cpu().numpy()  # Convert to numpy array on CPU
    return  embedding

# 计算相似度
def compute_similarity(sql1, sql2, tokenizer, model, device):
    vec1 = get_query_embedding(sql1, tokenizer, model, device)
    vec2 = get_query_embedding(sql2, tokenizer, model, device)
    similarity = torch.nn.functional.cosine_similarity(vec1, vec2).item()

    return similarity