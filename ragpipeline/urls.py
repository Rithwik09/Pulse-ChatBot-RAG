from django.urls import path
from ragpipeline.views import RAGView, RAGViewVersion2

urlpatterns = [
    path("rag/", RAGView.as_view(), name="rag-endpoint"),
    path("rag/v2/", RAGViewVersion2.as_view(), name="rag-endpoint-v2"),
]
