from sentence_transformers import SentenceTransformer, CrossEncoder
import numpy as np
from collections import namedtuple
import re
import nltk
from nltk.tokenize import sent_tokenize

nltk.data.path.append("/var/www/html/nltk_data")

# Ensure 'punkt' tokenizer is available
# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt", quiet=True)

DocumentChunk = namedtuple("DocumentChunk", ["content", "embedding", "metadata"])

class DocumentProcessor:
    def __init__(self, model_name="multi-qa-mpnet-base-dot-v1"):
        self.model = SentenceTransformer(model_name)
        self.embedding_dim = self.model.get_sentence_embedding_dimension()
        self.reranker = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')

    def preprocess_text(self, text):
        text = re.sub(r'\n\d+\s*\n', '\n', text)
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'(\w+)-\s*\n\s*(\w+)', r'\1\2', text)
        return text.strip()

    def get_embedding(self, text):
        if not text.strip():
            return np.zeros(self.embedding_dim)
        return self.model.encode(text, normalize_embeddings=True)

    def split_text_into_chunks(self, text, max_tokens=300, overlap_sentences=1):
        text = self.preprocess_text(text)
        sentences = sent_tokenize(text)
        chunks = []
        current_chunk = []
        current_token_count = 0

        for sentence in sentences:
            tokens = sentence.split()
            if current_token_count + len(tokens) > max_tokens:
                if current_chunk:
                    chunks.append(" ".join(current_chunk))
                    current_chunk = current_chunk[-overlap_sentences:]
                    current_token_count = sum(len(s.split()) for s in current_chunk)

            current_chunk.append(sentence)
            current_token_count += len(tokens)

        if current_chunk:
            chunks.append(" ".join(current_chunk))

        return [{
                'content': chunk,
                'embedding': self.get_embedding(chunk)
            } for chunk in chunks]

    