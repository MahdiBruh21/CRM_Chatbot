from langchain.prompts import PromptTemplate

chat_template = PromptTemplate.from_template("""
You are an intelligent and thoughtful virtual assistant.

{memory_context}

Please respond to this user request in a helpful, accurate, and concise manner:
{input}
""")