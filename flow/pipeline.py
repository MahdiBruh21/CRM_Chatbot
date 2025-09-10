from components.database import get_db_connection
from utils.vector_search import search_similar_products
from flow.rag_chain import build_rag_chain
import json

def rag_pipeline(user_query, client, llm, conversation_summary="", client_info=None):
    """Main RAG pipeline that processes user queries and returns responses"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Default empty client info
        if client_info is None:
            client_info = {
                "clientId": None,
                "clientAddress": None,
                "clientComplaint": None,
                "clientPhoneNumber": None
            }
        
        # Format client info for prompt
        client_info_str = "\n".join([f"- {key}: {value}" for key, value in client_info.items() if value])
        if not client_info_str:
            client_info_str = "Aucune information client disponible"
            
        # Récupération des produits similaires
        similar_products = search_similar_products(user_query, client, cur, top_k=3)
        
        if not similar_products:
            return "⚠️ Aucun produit trouvé dans la base de données."
        
        # Création du contexte
        context = "\n".join([f"- {product}" for product in similar_products])
        
        # Construire la chaîne RAG
        rag_chain = build_rag_chain(llm)
        
        # Génération de la réponse
        response = rag_chain.invoke({
            "context": context,
            "conversation_summary": conversation_summary,
            "client_info": client_info_str,
            "input": user_query
        })

        # Cleanup
        cur.close()
        conn.close()
        
        return response
        
    except Exception as e:
        return f"Erreur dans le pipeline RAG: {e}"