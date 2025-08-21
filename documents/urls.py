from django.urls import path
from .views import upload_document, delete_document, list_documents, restore_document, list_documents_deleted
from .views import search_documents, permanent_delete_document, view_document, get_document_info


urlpatterns = [
    path('upload/', upload_document, name='upload-document'),
    path('list/', list_documents, name='list_documents'),
    path('deleted_list/', list_documents_deleted, name='list_documents_deleted'),
    path('soft-delete/<int:document_id>/', delete_document, name='delete_document'), 
    path('restore/<int:document_id>/', restore_document, name='restore_document'),
    path('search/', search_documents, name='search_documents'),
    path('delete/<int:document_id>/', permanent_delete_document, name='permanent_delete_document'),
    path('<int:doc_id>/', view_document, name='view-document'),
    path('total_document_info/', get_document_info, name='get_document_info'),
]
