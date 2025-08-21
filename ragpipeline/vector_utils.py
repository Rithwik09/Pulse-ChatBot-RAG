# import numpy as np
# from rank_bm25 import BM25Okapi
# from nltk.tokenize import sent_tokenize
# from sentence_transformers import SentenceTransformer, CrossEncoder

# class DocumentChunk:
#     def __init__(self, content, embedding, metadata=None):
#         self.content = content
#         self.embedding = embedding
#         self.metadata = metadata or {}

# class DocumentProcessor:
#     def __init__(self):
#         self.encoder = SentenceTransformer("all-MiniLM-L6-v2")
#         self.reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

#     def get_embedding(self, text: str):
#         return self.encoder.encode(text)

#     def hybrid_search(self, query, chunks, top_k=5, alpha=0.7):
#         query_embedding = self.get_embedding(query)
#         semantic_scores = [
#             (chunk, np.dot(query_embedding, chunk.embedding)) for chunk in chunks
#         ]

#         tokenized_chunks = [chunk.content.split() for chunk in chunks]
#         bm25 = BM25Okapi(tokenized_chunks)
#         tokenized_query = query.split()
#         bm25_scores = bm25.get_scores(tokenized_query)

#         max_bm25 = max(bm25_scores) if bm25_scores else 1
#         normalized_bm25 = [s / max_bm25 for s in bm25_scores]

#         final_scores = []
#         for i, (chunk, sem_score) in enumerate(semantic_scores):
#             exact_match_bonus = 0
#             for sentence in sent_tokenize(chunk.content):
#                 if sentence.strip().lower() == query.strip().lower():
#                     exact_match_bonus = 1.0
#                     break
#             combined = (alpha * sem_score) + ((1 - alpha) * normalized_bm25[i]) + exact_match_bonus
#             final_scores.append((chunk, combined))

#         final_scores.sort(key=lambda x: x[1], reverse=True)
#         return final_scores[:top_k]

#     def rerank_results(self, query, initial_results, top_k=3):
#         pairs = [[query, chunk.content] for chunk, _ in initial_results]
#         scores = self.reranker.predict(pairs)

#         reranked = [
#             (initial_results[i][0], float(scores[i]))
#             for i in range(len(scores))
#         ]
#         reranked.sort(key=lambda x: x[1], reverse=True)
#         print(f"🔄 CrossEncoder reranked {len(reranked)} results")
#         return reranked[:top_k]


import numpy as np
from typing import List, Tuple, Dict
from dataclasses import dataclass
from rank_bm25 import BM25Okapi
from nltk.tokenize import sent_tokenize
from sentence_transformers import SentenceTransformer, CrossEncoder

@dataclass
class DocumentChunk:
    content: str
    embedding: np.ndarray
    metadata: Dict

class DocumentProcessor:
    def __init__(self):
        # Set up your embedder and reranker models
        self.embedder = SentenceTransformer("multi-qa-mpnet-base-dot-v1")
        self.reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

    def split_text_into_chunks(self, text: str, max_tokens: int = 500) -> List[DocumentChunk]:
        paragraphs = text.split("\n\n")
        chunks = []
        for i, para in enumerate(paragraphs):
            para = para.strip()
            if para:
                embedding = self.get_embedding(para)
                chunk = DocumentChunk(content=para, embedding=embedding, metadata={"chunk_index": i})
                chunks.append(chunk)
        return chunks

    def get_embedding(self, text: str) -> np.ndarray:
        return np.array(self.embedder.encode(text, convert_to_numpy=True))

    def hybrid_search(
        self, 
        query: str, 
        chunks: List[DocumentChunk], 
        top_k: int = 5, 
        alpha: float = 0.7
    ) -> List[Tuple[DocumentChunk, float]]:
        """Combine semantic search with BM25 keyword search"""
        query_embedding = self.get_embedding(query)

        # Semantic similarity (cosine via dot product since embeddings are normalized)
        semantic_scores = []
        for chunk in chunks:
            similarity = np.dot(query_embedding, chunk.embedding)
            semantic_scores.append((chunk, similarity))

        # BM25 keyword search
        tokenized_chunks = [chunk.content.split() for chunk in chunks]
        bm25 = BM25Okapi(tokenized_chunks)
        tokenized_query = query.split()
        bm25_scores = bm25.get_scores(tokenized_query)

        # Normalize BM25
        if bm25_scores.size > 0:
          max_bm25 = max(bm25_scores)
        else:
             max_bm25 = 1
        normalized_bm25 = [score / max_bm25 for score in bm25_scores]
        

        # Combine both scores
        final_scores = []
        for i, (chunk, semantic_score) in enumerate(semantic_scores):
            exact_match_bonus = 0
            for sentence in sent_tokenize(chunk.content):
                if sentence.strip().lower() == query.strip().lower():
                    exact_match_bonus = 1.0
                    break

            combined_score = (
                alpha * semantic_score +
                (1 - alpha) * normalized_bm25[i] +
                exact_match_bonus
            )
            final_scores.append((chunk, combined_score))

        final_scores.sort(key=lambda x: x[1], reverse=True)
        return final_scores[:top_k]

    def rerank_results(self, query: str, initial_results: List[Tuple[DocumentChunk, float]], top_k: int = 3):
        pairs = [[query, chunk.content] for chunk, _ in initial_results]
        scores = self.reranker.predict(pairs)
        print(f"CrossEncoder scoresin rerank: {scores}")
        reranked = [
            (initial_results[i][0], float(scores[i]))
            for i in range(len(scores))
        ]
        reranked.sort(key=lambda x: x[1], reverse=True)
        print(f"🔄 CrossEncoder reranked {len(reranked)} results")
        return reranked[:top_k]
