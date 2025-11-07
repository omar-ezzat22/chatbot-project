import logging
import os
import json
import uuid
import sqlite3
from typing import Optional, List, Dict, Any
import time
import importlib.util

import yaml
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_core.embeddings import Embeddings

# Configure logging
logging.basicConfig(level=logging.INFO, 
                   format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def load_config(config_file: str = "config.yaml"):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    full_path = os.path.join(script_dir, config_file)
    
    if not os.path.exists(full_path):
        print(f"❌ ERROR: Config file missing at {full_path}")
        raise FileNotFoundError(f"Configuration file not found at: {full_path}")
        
    with open(full_path) as file:
        return yaml.safe_load(file)

class SimpleFallbackEmbeddings(Embeddings):
    def __init__(self):
        print("⚠️ WARNING: Activated SIMPLE FALLBACK mode (Dumb mode).")
        logger.info("Using simple fallback embeddings")
        
    def _text_to_vector(self, text):
        vector = [0] * 512
        for char in text:
            index = hash(char) % 512
            vector[index] += 1
        total = sum(vector) or 1
        return [v/total for v in vector]
    
    def embed_documents(self, texts):
        return [self._text_to_vector(text) for text in texts]
    
    def embed_query(self, text):
        return self._text_to_vector(text)

class CustomEmbeddings(Embeddings):
    def __init__(self, google_key, openai_key):
        self.google_key = google_key
        self.openai_key = openai_key
        self.working_google_model = None 
        self.embedding_provider = self._setup_embedding_provider()
        
    def _setup_embedding_provider(self):
        # 1. Try OpenAI First
        if self.openai_key:
            try:
                if importlib.util.find_spec("openai"):
                    import openai
                    openai.api_key = self.openai_key
                    try:
                        client = openai.OpenAI(api_key=self.openai_key)
                        client.models.list()
                        print("✅ DEBUG: OpenAI Connected Successfully!")
                        return "openai"
                    except: pass
            except: pass

        # 2. Try Google AI (AUTO DISCOVERY MODE)
        print("🔍 DEBUG: Attempting to connect to Google AI...")
        try:
            import google.generativeai as genai
            if not self.google_key or "AIza" not in self.google_key:
                 print("❌ DEBUG: Google API Key looks invalid.")
            else:
                genai.configure(api_key=self.google_key)
                
                # Ask Google what models are available for this key
                print("   ... Fetching available models list from Google...")
                available_models = []
                try:
                    for m in genai.list_models():
                        if 'generateContent' in m.supported_generation_methods:
                            available_models.append(m.name)
                except Exception as e:
                    print(f"❌ DEBUG: Could not list models: {e}")

                if not available_models:
                    print("❌ DEBUG: No models found. Trying hardcoded fallbacks.")
                    available_models = ["models/gemini-1.5-flash", "models/gemini-pro"]
                else:
                    print(f"   ✨ Found models: {available_models}")

                # Try found models
                for model_name in available_models:
                    try:
                        print(f"   ... Testing model: {model_name}")
                        model = genai.GenerativeModel(model_name)
                        model.generate_content("Hello")
                        print(f"✅ DEBUG: Success! Using model: {model_name}")
                        self.working_google_model = model_name
                        return "google"
                    except Exception as e:
                        print(f"   ❌ {model_name} failed: {str(e)[:50]}...")
                        continue

        except Exception as e:
            print(f"❌ DEBUG: Google AI Library Error: {e}")
            
        print("⚠️ DEBUG: All providers failed. Falling back to dumb mode.")
        return "fallback"
    
    def _extract_google_embedding(self, response):
        if isinstance(response, dict) and 'embedding' in response:
            return response['embedding']
        elif hasattr(response, 'embedding'):
            return response.embedding
        return []

    def embed_documents(self, texts):
        if self.embedding_provider == "google":
            try:
                import google.generativeai as genai
                result = []
                for text in texts:
                    # Embedding usually works with embedding-001
                    embedding_response = genai.embed_content(
                        model="models/embedding-001",
                        content=text,
                        task_type="RETRIEVAL_DOCUMENT",
                    )
                    if isinstance(embedding_response, dict):
                        result.append(embedding_response['embedding'])
                    else:
                        result.append(embedding_response.embedding)
                return result
            except:
                self.embedding_provider = "fallback"
                
        elif self.embedding_provider == "openai":
            try:
                import openai
                client = openai.OpenAI(api_key=self.openai_key)
                response = client.embeddings.create(input=texts, model="text-embedding-ada-002")
                return [data.embedding for data in response.data]
            except:
                 self.embedding_provider = "fallback"

        fallback = SimpleFallbackEmbeddings()
        return fallback.embed_documents(texts)
    
    def embed_query(self, text):
        if self.embedding_provider == "google":
            try:
                import google.generativeai as genai
                embedding_response = genai.embed_content(
                    model="models/embedding-001",
                    content=text,
                    task_type="RETRIEVAL_QUERY",
                )
                if isinstance(embedding_response, dict):
                    return embedding_response['embedding']
                else:
                    return embedding_response.embedding
            except:
                self.embedding_provider = "fallback"

        elif self.embedding_provider == "openai":
            try:
                import openai
                client = openai.OpenAI(api_key=self.openai_key)
                response = client.embeddings.create(input=text, model="text-embedding-ada-002")
                return response.data[0].embedding
            except:
                 self.embedding_provider = "fallback"
        
        fallback = SimpleFallbackEmbeddings()
        return fallback.embed_query(text)

class ChatPDF:
    def __init__(self, config_file: str = "config.yaml"):
        config = load_config(config_file)
        self.google_key = config.get("gemini_api_key", "")
        self.openai_key = config.get("openai_api_key", "")
        
        self.model_providers = []
        self.db_path = "knowledge_base.db"
        self.initialize_sqlite_db()
        self.index_path = "faiss_index"
        os.makedirs(self.index_path, exist_ok=True)
        self.vector_store = None
        
        # Initialize embeddings first to find working model
        self.embeddings = CustomEmbeddings(self.google_key, self.openai_key)
        self._setup_llm_providers() 
        
        self.text_splitter = RecursiveCharacterTextSplitter(chunk_size=1024, chunk_overlap=100)
        
        self.prompt_template = """
You are an expert Egyptologist assistant. Use the following context to answer the user's question.

Context:
{context}

Question:
{question}

Instructions:
1. Answer strictly based on the provided context.
2. If the Question is in Arabic, you MUST answer in Arabic. If English, answer in English.
3. Keep the answer concise and accurate.
4. Do not use phrases like "Based on the document".
"""
        if os.path.exists(os.path.join(self.index_path, "index.faiss")):
            try:
                self.vector_store = FAISS.load_local(
                    self.index_path, 
                    self.embeddings, 
                    allow_dangerous_deserialization=True
                )
                logger.info("Successfully loaded existing FAISS index")
            except Exception as e:
                logger.warning(f"Failed to load existing index: {e}")
                self.vector_store = None

    def _setup_llm_providers(self):
        # Setup OpenAI
        if self.embeddings.embedding_provider == "openai":
             self.model_providers.append({"name": "openai", "models": ["gpt-3.5-turbo"]})

        # Setup Google (Use the auto-detected model)
        if self.embeddings.embedding_provider == "google":
            working_model = getattr(self.embeddings, 'working_google_model', None)
            if not working_model: working_model = "models/gemini-pro" # Last resort
            self.model_providers.append({"name": "google", "models": [working_model]})
            
        self.model_providers.append({"name": "fallback", "models": ["simple-template"]})

    def initialize_sqlite_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('CREATE TABLE IF NOT EXISTS documents (id TEXT PRIMARY KEY, content TEXT, metadata TEXT)')
        conn.commit()
        conn.close()

    def save_document_metadata(self, document_id, content, metadata):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        if isinstance(metadata, dict): metadata = json.dumps(metadata)
        cursor.execute("INSERT OR REPLACE INTO documents (id, content, metadata) VALUES (?, ?, ?)", (document_id, content, metadata))
        conn.commit()
        conn.close()

    def upload_and_index_pdf(self, pdf_file_path: str):
        try:
            docs = PyPDFLoader(file_path=pdf_file_path).load()
            chunks = self.text_splitter.split_documents(docs)
            for i, chunk in enumerate(chunks):
                doc_id = str(uuid.uuid4())
                self.save_document_metadata(doc_id, chunk.page_content, chunk.metadata)
                chunk.metadata["doc_id"] = doc_id

            if self.vector_store is None:
                self.vector_store = FAISS.from_documents(chunks, self.embeddings)
            else:
                self.vector_store.add_documents(chunks)
            self.vector_store.save_local(self.index_path)
            logger.info("Indexed successfully")
        except Exception as e:
            logger.error(f"Error in upload_and_index_pdf: {str(e)}")
            raise

    def _generate_with_google(self, prompt: str) -> str:
        import google.generativeai as genai
        model_name = getattr(self.embeddings, 'working_google_model', 'models/gemini-pro')
        model = genai.GenerativeModel(model_name)
        response = model.generate_content(prompt)
        return response.text

    def _generate_with_openai(self, prompt: str) -> str:
        import openai
        client = openai.OpenAI(api_key=self.openai_key)
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content

    def _generate_with_fallback(self, prompt: str, context: str, question: str) -> str:
        return "⚠️ Error: AI Disconnected. Please check the terminal for the red error message."

    def query_with_context(self, query: str, conversation_history: Optional[List[str]] = None):
        if not self.vector_store:
            try:
                self.vector_store = FAISS.load_local(self.index_path, self.embeddings, allow_dangerous_deserialization=True)
            except:
                return "System initializing..."
        
        retriever = self.vector_store.as_retriever(search_kwargs={"k": 5})
        docs = retriever.invoke(query)
        
        context = "\n\n".join([d.page_content for d in docs])
        prompt = self.prompt_template.format(context=context, question=query)
        
        for provider in self.model_providers:
            try:
                if provider["name"] == "openai":
                    return self._generate_with_openai(prompt)
                elif provider["name"] == "google":
                    return self._generate_with_google(prompt)
                elif provider["name"] == "fallback":
                    return self._generate_with_fallback(prompt, context, query)
            except Exception as e:
                logger.error(f"Provider {provider['name']} failed: {e}")
        return "Connection failed."