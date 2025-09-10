import os
from dotenv import load_dotenv
from openai import AzureOpenAI
from langchain_ollama import OllamaLLM

def initialize_models():
    """Initialize and return Azure embeddings client and Ollama LLM"""
    load_dotenv()
    API_URL = os.getenv("API_URL")

    # Azure OpenAI for embeddings
    client = AzureOpenAI(
        api_key=os.getenv("Embeddings_API_KEY"),
        api_version=os.getenv("api_version"),
        azure_endpoint=os.getenv("endpoint")
    )

    # Ollama for LLM
    llm = OllamaLLM(
        base_url=API_URL,
        model="command-r7b-arabic",
    )
    
    return client, llm