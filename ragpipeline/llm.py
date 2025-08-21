import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(api_key=os.getenv("OPEN_AI_API_KEY"))

def llm_generate_response(context: str, question: str) -> str:
    try:
        response = client.chat.completions.create(
            model="gpt-4.1-nano",  
            messages=[
                #{"role": "system", "content": "You are a an assistant to the employees, clients, customers, prospects keeping them aware, a constant connection to the heartbeat of the company — its latest updates, processes, culture, and knowledge by answering questions using the provided context"},
                #{"role": "system", "content": "You are a an assistant to the employees, clients, customers, prospects keeping them aware with latest updates and knowledge by answering questions using the provided context"},
                {"role": "system", "content": "You are a an assistant to the employees, clients, customers, prospects by answering questions using the provided context"},
                {"role": "user", "content": f"Context:\n{context}"},
                {"role": "user", "content": f"Question:\n{question}"}
            ],
            temperature=0.7,
            max_tokens=300
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print("❌ Error during LLM generation:", e)
        return "LLM generation failed."
    
    
def llm_generate_response_version_2(context: str, chat_history: str, question: str) -> str:
    try:
        full_prompt = (
            # f"You are HR assistant that answers questions using the provided context.\n\n"
            f"Context:\n{context}\n\n"
            f"Conversation so far:\n{chat_history}\n"
            f"User: {question}\n"
            f"Bot:"
        )
        print(full_prompt)
        response = client.chat.completions.create(
            model="gpt-4.1-nano",  # Use your actual model
            messages=[
                {"role": "system", "content": "You are a HR assistant that answers questions using the provided context and pervious chats."},
                {"role": "user", "content": full_prompt}
            ],
            temperature=0.8,
            max_tokens=550
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print("❌ Error during LLM generation:", e)
        return "LLM generation failed."