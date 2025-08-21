import numpy as np
from ragpipeline.vector_utils import DocumentProcessor, DocumentChunk
from documents.models import DocumentChunk as DBChunk  # Django model
from typing import List, Tuple
from ragpipeline.llm import llm_generate_response



processor = DocumentProcessor()

def semantic_search(query: str, top_k: int = 5) -> List[Tuple[DocumentChunk, float]]:
    print(f"🔍 semantic_search for query: {query}")

    db_chunks = DBChunk.objects.all()

    memory_chunks = []
    for i, db_chunk in enumerate(db_chunks):
        emb = np.array(db_chunk.embedding, dtype=np.float32)
        metadata = {
            "document_id": db_chunk.document_id,
            "chunk_index": i,
        }
        memory_chunks.append(DocumentChunk(db_chunk.content, emb, metadata))

    initial = processor.hybrid_search(query, memory_chunks, top_k=top_k)
    final = processor.rerank_results(query, initial, top_k=top_k)
    return final


def rag_pipeline(query: str, top_k: int = 5) -> dict:
    print(f"🤖 RAG pipeline triggered for query: {query}")

    final_chunks = semantic_search(query, top_k=top_k)

    top_chunk = final_chunks[0][0] if final_chunks else None
    context = top_chunk.content if top_chunk else ""

    answer = llm_generate_response(context, query)

    chunks = [
        {
            "content": chunk.content,
            "score": float(score),
            "document_id": chunk.metadata.get("document_id"),
            "chunk_index": chunk.metadata.get("chunk_index"),
        }
        for chunk, score in final_chunks
    ]

    return {
        "question": query,
        "answer": answer,
        "context": context,
        "chunks": chunks
    }