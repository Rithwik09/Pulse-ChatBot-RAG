from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from ragpipeline.vector_utils import DocumentProcessor, DocumentChunk
from ragpipeline.llm import llm_generate_response, llm_generate_response_version_2
from documents.models import DocumentChunk as DBChunk
from rest_framework.permissions import AllowAny 
from rest_framework.authentication import BasicAuthentication
import numpy as np
import json
from .base import CsrfExemptAPIView


processor = DocumentProcessor()


class RAGView(CsrfExemptAPIView):
     authentication_classes = []  # ✅ No auth
     permission_classes = [AllowAny] 
     
     def post(self, request, *args, **kwargs):
        query = request.data.get("query", "").strip()
        if not query:
            return Response({"error": "Query is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            # 1. Load chunks from DB
            db_chunks = DBChunk.objects.all()
            processor_chunks = []
            for i, db_chunk in enumerate(db_chunks):
                emb = np.array(db_chunk.embedding, dtype=np.float32)
                metadata = {
                    "document_id": db_chunk.document.id,
                    "chunk_index": i,
                    "document_title": db_chunk.document.title,
                }
                processor_chunks.append(DocumentChunk(db_chunk.content, emb, metadata))
            print(f"🔍 Loaded {len(processor_chunks)} chunks into processor.")
            # print(f"🔍 Loaded {(processor_chunks)} chunks into processor.")
            # 2. Run hybrid search
            initial = processor.hybrid_search(query, processor_chunks, top_k=5)
            # final = processor.rerank_results(query, initial, top_k=5)

            # 4. Prepare context (e.g., top-1 chunk)
            context_chunk = initial[0][0] if initial else None
            context_text = context_chunk.content if context_chunk else ""

            # 5. Generate answer from LLM
            generated_answer = llm_generate_response(context_text, query)

            return Response({
                "question": query,
                "answer": generated_answer,
                "context": context_text,
            })

        except Exception as e:
            print("❌ RAG error:", e)
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        
class RAGViewVersion2(APIView):
    def post(self, request, *args, **kwargs):
        query = request.data.get("query", "").strip()
        raw_messages = request.data.get("msg", "[]")

        try:
            messages = json.loads(raw_messages)
        except json.JSONDecodeError:
            messages = []

        if not query:
            return Response({"error": "Query is required."}, status=status.HTTP_400_BAD_REQUEST)

        # Format previous messages as conversation history
        formatted_conversation = ""
        for msg in messages:
            sender = msg.get("sender", "").strip().capitalize()
            content = msg.get("content", "").strip()
            if sender and content:
                formatted_conversation += f"{sender}: {content}\n"
        
        try:
            # 1. Load chunks from DB
            db_chunks = DBChunk.objects.all()
            processor_chunks = []
            for i, db_chunk in enumerate(db_chunks):
                emb = np.array(db_chunk.embedding, dtype=np.float32)
                metadata = {
                    "document_id": db_chunk.document.id,
                    "chunk_index": i,
                    "document_title": db_chunk.document.title,
                }
                processor_chunks.append(DocumentChunk(db_chunk.content, emb, metadata))
            print(f"🔍 Loaded {len(processor_chunks)} chunks into processor.")

            # 2. Run hybrid search
            initial = processor.hybrid_search(query, processor_chunks, top_k=10)
            final = processor.rerank_results(query, initial, top_k=5)

            # 3. Prepare context (e.g., top-1 chunk)
            context_chunk = final[0][0] if final else None
            context_text = context_chunk.content if context_chunk else ""

            # 4. Generate answer with LLM using conversation history
            generated_answer = llm_generate_response_version_2(context_text, formatted_conversation, query)

            return Response({
                "question": query,
                "answer": generated_answer,
                "context": context_text,
            })

        except Exception as e:
            print("❌ RAG error:", e)
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)