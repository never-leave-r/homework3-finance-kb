"""LSA稠密向量索引：语料学习TF-IDF -> 随机化SVD -> 128维余弦检索。
不是预训练神经embedding。与BM25独立计算，通过RRF融合，保存可重建索引。
"""
import json,hashlib,collections
import numpy as np
from finance_kb import ROOT,read,write,tokens
def corpus_hash():return hashlib.sha256((ROOT/'chunks.json').read_bytes()).hexdigest()
def build_vector():
 chunks=read('chunks.json');docs=[collections.Counter(tokens(c['text'])) for c in chunks]
 df=collections.Counter(t for d in docs for t in d)
 terms=[t for t,n in df.most_common(6000) if n>=2 and len(t)>1];vocab={t:i for i,t in enumerate(terms)}
 idf=np.array([np.log((1+len(docs))/(1+df[t]))+1 for t in terms],dtype=np.float32)
 matrix=np.zeros((len(docs),len(terms)),dtype=np.float32)
 for i,d in enumerate(docs):
  for t,n in d.items():
   if t in vocab:matrix[i,vocab[t]]=(1+np.log(n))*idf[vocab[t]]
 matrix/=np.maximum(np.linalg.norm(matrix,axis=1,keepdims=True),1e-9)
 dimension=min(128,min(matrix.shape)-1);rng=np.random.default_rng(2024)
 sample=matrix @ rng.standard_normal((matrix.shape[1],dimension+16),dtype=np.float32)
 for _ in range(2):sample=matrix @ (matrix.T @ sample)
 q,_=np.linalg.qr(sample);_,singular,vt=np.linalg.svd(q.T @ matrix,full_matrices=False)
 projection=vt[:dimension].T;vectors=matrix @ projection
 vectors/=np.maximum(np.linalg.norm(vectors,axis=1,keepdims=True),1e-9)
 np.savez_compressed(ROOT/'vectors.npz',projection=projection,idf=idf,vectors=vectors)
 write('vector_meta.json',dict(method='TF-IDF + randomized truncated SVD (LSA), cosine',dimension=dimension,terms=terms,chunks=len(chunks),corpus_sha256=corpus_hash(),seed=2024,neural_embedding=False))
 print('vector index',vectors.shape,flush=True)
class VectorIndex:
 def __init__(self):
  meta=read('vector_meta.json')
  if meta['corpus_sha256']!=corpus_hash():raise ValueError('Vector index stale: run python vector_index.py')
  self.meta=meta;self.vocab={t:i for i,t in enumerate(meta['terms'])};a=np.load(ROOT/'vectors.npz');self.projection=a['projection'];self.idf=a['idf'];self.vectors=a['vectors']
 def scores(self,question):
  x=np.zeros(len(self.vocab),dtype=np.float32)
  for t,n in collections.Counter(tokens(question)).items():
   if t in self.vocab:x[self.vocab[t]]=(1+np.log(n))*self.idf[self.vocab[t]]
  v=x @ self.projection;v/=max(float(np.linalg.norm(v)),1e-9)
  return self.vectors @ v
if __name__=='__main__':build_vector()
