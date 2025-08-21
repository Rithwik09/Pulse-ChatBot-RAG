import os
import tempfile
from django.utils import timezone
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from documents.serializers import DocumentSerializer
from accounts.authentication import CookieJWTAuthentication
from rest_framework import status
from django.db import models
from django.db.models import Sum


from .models import Document, DocumentChunk
from .pdf_parser import extract_text
from .vector_utils import DocumentProcessor

processor = DocumentProcessor()

class DocumentPagination(PageNumberPagination):
    page_size = 10  # Default page size
    page_size_query_param = 'page_size'
    max_page_size = 100

# @api_view(['POST'])
# @authentication_classes([CookieJWTAuthentication])
# @permission_classes([IsAuthenticated])
# @parser_classes([MultiPartParser, FormParser])
# def upload_document(request):
#     title = request.data.get('title')
#     pdf_file = request.FILES.get('file')
#     size = request.data.get('size')
#     type = request.data.get('type')
    
#     if not title or not pdf_file:
#         return Response({'error': 'Title and PDF file are required.'}, status=status.HTTP_400_BAD_REQUEST)

#     try:
#         # Step 1: Save document without file first (to get ID)
#         doc = Document.objects.create(title=title, size=size , type=type)

#         # Step 2: Save the uploaded file to the model's file field
#         doc.file.save(pdf_file.name, pdf_file, save=True)  # `save=True` updates the instance

#         # Step 3: Save to a temporary location for parsing
#         with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
#             for chunk in pdf_file.chunks():
#                 tmp.write(chunk)
#             tmp_path = tmp.name

#         # Step 4: Extract content and create chunks
#         content = extract_text_from_pdf(tmp_path)
#         chunks = processor.split_text_into_chunks(content)

#         for i, chunk in enumerate(chunks):
#             DocumentChunk.objects.create(
#                 document=doc,
#                 content=chunk['content'],
#                 embedding=chunk['embedding'],
#                 chunk_index=i
#             )

#         # Optional: Return file URL
#         file_url = request.build_absolute_uri(doc.file.url)
#         return Response({
#             'message': f'Document \"{title}\" uploaded and processed successfully.',
#             'id': doc.id,
#             'file_url': file_url
#         }, status=status.HTTP_201_CREATED)

#     except Exception as e:
#         return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@authentication_classes([CookieJWTAuthentication])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def upload_document(request):
    title = request.data.get('title')
    uploaded_file = request.FILES.get('file')
    size = request.data.get('size')
    doc_type = request.data.get('type')  # renamed from 'type' to avoid shadowing built-in

    if not title or not uploaded_file:
        return Response({'error': 'Title and file are required.'}, status=status.HTTP_400_BAD_REQUEST)

    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext not in [".pdf", ".docx", ".txt"]:
        return Response({'error': 'Unsupported file type. Only PDF, DOCX, and TXT are supported.'},
                        status=status.HTTP_400_BAD_REQUEST)

    try:
        # Step 1: Save document object
        doc = Document.objects.create(title=title, size=size, type=doc_type)

        # Step 2: Save actual file to model field
        doc.file.save(uploaded_file.name, uploaded_file, save=True)

        # Step 3: Save temporarily for parsing
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            for chunk in uploaded_file.chunks():
                tmp.write(chunk)
            tmp_path = tmp.name

        # Step 4: Extract content and create chunks
        content = extract_text(tmp_path)
        print(f"Extracted content length: {len(content)} characters")
        print(f"Content preview:", content[:1000])  # Print first 1000 characters for debugging
        chunks = processor.split_text_into_chunks(content)

        for i, chunk in enumerate(chunks):
            DocumentChunk.objects.create(
                document=doc,
                content=chunk['content'],
                embedding=chunk['embedding'],
                chunk_index=i
            )

        # Step 5: Response
        file_url = request.build_absolute_uri(doc.file.url)
        return Response({
            'message': f'Document \"{title}\" uploaded and processed successfully.',
            'id': doc.id,
            'file_url': file_url
        }, status=status.HTTP_201_CREATED)

    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    
    
@api_view(['GET'])
@authentication_classes([CookieJWTAuthentication])
@permission_classes([IsAuthenticated])
def get_document_info(request):
    total_documents = Document.objects.filter(deleted_at__isnull=True).count()
    total_deleted_documents = Document.objects.filter(deleted_at__isnull=False).count()
    total_size = Document.objects.filter(deleted_at__isnull=True).aggregate(total_size=Sum('size'))['total_size'] or 0

    return Response({
        'total_documents': total_documents,
        'total_deleted_documents': total_deleted_documents,
        'total_size': total_size
    }, status=status.HTTP_200_OK)
    
@api_view(['GET'])
@authentication_classes([CookieJWTAuthentication])
@permission_classes([IsAuthenticated])
def list_documents(request):
    documents = Document.objects.filter(deleted_at__isnull=True).order_by('-uploaded_at')
    paginator = DocumentPagination()
    result_page = paginator.paginate_queryset(documents, request)
    if result_page is None:
        return Response([])
    data = [{'id': doc.id, 'title': doc.title, 'doc_type' : doc.type} for doc in result_page]
    return paginator.get_paginated_response(data)


@api_view(['GET'])
@authentication_classes([CookieJWTAuthentication])
@permission_classes([IsAuthenticated])
def list_documents_deleted(request):
    documents = Document.objects.filter(deleted_at__isnull=False).order_by('-deleted_at')
    paginator = DocumentPagination()
    result_page = paginator.paginate_queryset(documents, request)
    
    document_list = [
        {
            'id': doc.id,
            'title': doc.title,
            'deleted_at': doc.deleted_at.isoformat() if doc.deleted_at else None
        }
        for doc in result_page
    ]
    
    return paginator.get_paginated_response(document_list)


@api_view(['DELETE'])
@authentication_classes([CookieJWTAuthentication])
@permission_classes([IsAuthenticated])
def delete_document(request, document_id):
    try:
        document = Document.objects.get(id=document_id)
        if document.deleted_at:
            return Response({'error': f'Document {document_id} already deleted.'}, status=status.HTTP_400_BAD_REQUEST)

        document.deleted_at = timezone.now()
        document.save()

        # Remove all chunks (not the document itself)
        document.chunks.all().delete()

        return Response({'message': f'Document {document_id} soft-deleted and its chunks removed.'}, status=status.HTTP_200_OK)
    except Document.DoesNotExist:
        return Response({'error': f'Document {document_id} not found.'}, status=status.HTTP_404_NOT_FOUND)
    
    
@api_view(['POST'])
@authentication_classes([CookieJWTAuthentication])
@permission_classes([IsAuthenticated])
def restore_document(request, document_id):
    print(f"Restoring document with ID: {document_id}")
    try:
        document = Document.objects.get(id=document_id)

        if not document.deleted_at:
            return Response({'message': f'Document {document_id} is not deleted.'}, status=status.HTTP_400_BAD_REQUEST)

        if not document.file:
            return Response({'error': 'Document file not available for restoration.'}, status=status.HTTP_400_BAD_REQUEST)

        # Save file to temp location for parsing
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            for chunk in document.file.chunks():
             tmp.write(chunk)
             tmp_path = tmp.name

        # Re-process the document   
        content = extract_text_from_pdf(tmp_path)
        chunks = processor.split_text_into_chunks(content)

        for i, chunk in enumerate(chunks):
            DocumentChunk.objects.create(
                document=document,
                content=chunk['content'],
                embedding=chunk['embedding'],
                chunk_index=i
            )

        # Unmark deleted
        document.deleted_at = None
        document.save()

        return Response({'message': f'Document {document_id} restored with {len(chunks)} chunks.'}, status=status.HTTP_200_OK)

    except Document.DoesNotExist:
        return Response({'error': f'Document {document_id} not found.'}, status=status.HTTP_404_NOT_FOUND)  
      
    
@api_view(['GET'])
@authentication_classes([CookieJWTAuthentication])
@permission_classes([IsAuthenticated])
def search_documents(request):
    query = request.GET.get("q", "")
    print(f"Search query: {query}")
    if not query:
        return Response({"detail": "Missing search query."}, status=status.HTTP_400_BAD_REQUEST)

    documents = Document.objects.filter(title__icontains=query).order_by('-uploaded_at')    
    
    if not documents.exists():
        return Response({"detail": "No documents found."}, status=status.HTTP_404_NOT_FOUND)

    serializer = DocumentSerializer(documents, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)



@api_view(['DELETE'])
@authentication_classes([CookieJWTAuthentication])
@permission_classes([IsAuthenticated])
def permanent_delete_document(request, document_id):
    try:
        
        document = Document.objects.get(id=document_id)
        
        # Delete the file from the storage (if it exists)
        if document.file and os.path.isfile(document.file.path):
            os.remove(document.file.path)

        # Delete the document, which will cascade and delete its chunks
        document.delete()

        return Response({'message': f'Document {document_id} permanently deleted.'}, status=status.HTTP_200_OK)

    except Document.DoesNotExist:
        return Response({'error': f'Document {document_id} not found.'}, status=status.HTTP_404_NOT_FOUND)

    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@authentication_classes([CookieJWTAuthentication])
@permission_classes([IsAuthenticated])
def view_document(request, doc_id):
    try:
        document = Document.objects.get(id=doc_id)
        file_url = request.build_absolute_uri(document.file.url)

        return Response({
            'id': document.id,
            'title': document.title,
            'file': file_url,
        })

    except Document.DoesNotExist:
        return Response({'error': 'Document not found.'}, status=status.HTTP_404_NOT_FOUND)