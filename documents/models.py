from django.db import models
from django.utils import timezone
from pgvector.django import VectorField

def document_upload_path(instance, filename):
    return f'documents/{filename}'

class Document(models.Model):
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to=document_upload_path, null=True, blank=True)
    size = models.PositiveIntegerField(null=True, blank=True)  # file size in bytes
    type = models.CharField(max_length=100, null=True, blank=True)  # file MIME type
    uploaded_at = models.DateTimeField(default=timezone.now)
    deleted_at = models.DateTimeField(null=True, blank=True)  # Soft delete

    class Meta:
        db_table = 'documents'

    def __str__(self):
        return self.title


class DocumentChunk(models.Model):
    content = models.TextField()
    embedding = VectorField()
    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name='chunks'
    )
    chunk_index = models.PositiveIntegerField()  # NEW: to keep order

    class Meta:
        db_table = 'document_chunks'
        unique_together = ('document', 'chunk_index')  # Ensures no duplicate indices

    def __str__(self):
        return f"Chunk {self.chunk_index} of '{self.document.title}'"