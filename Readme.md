rag_chatbot_backend/
│
├── manage.py
├── requirements.txt
├── .env
│
├── rag_chatbot_backend/              # Project settings
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
│
├── users/                            # Auth & user management
│   ├── migrations/
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   ├── urls.py
│   └── permissions.py
│
├── documents/                        # File upload, storage, listing
│   ├── migrations/
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   ├── urls.py
│   └── utils.py                      # PDF processing functions
│
├── chatbot/                          # Chat interface endpoints
│   ├── migrations/
│   ├── apps.py
│   ├── views.py
│   ├── urls.py
│   ├── serializers.py
│   └── prompts.py                    # (Optional) prompt templates etc.
│
├── rag_pipeline/                     # Optional: encapsulate RAG logic
│   ├── __init__.py
│   ├── embedder.py
│   ├── retriever.py
│   ├── vectorstore.py
│   └── utils.py
│
└── media/                            # Where uploaded PDFs are stored
    └── uploads/



#  Install PIPENV - Global

pip install pipenv 

#  SETUP 

python -m venv .venv

source venv/Scripts/activate

pip install -r requirements.txt


# Migrate Database 

python manage.py makemigrations

python manage.py migrate

# Run 

python manage.py runserver 

# Bind run to 0.0.0.0

python manage.py runserver 0.0.0.0:8000