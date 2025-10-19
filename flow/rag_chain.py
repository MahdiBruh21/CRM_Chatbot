from langchain.chains import LLMChain
from langchain_core.output_parsers import StrOutputParser

from prompt_templates.prompt_template import create_rag_prompt

def build_rag_chain(llm): 
    """Create and return the RAG chain with the specified LLM"""
    prompt = create_rag_prompt()
    chain = (prompt
            |llm
            |StrOutputParser())

    return chain