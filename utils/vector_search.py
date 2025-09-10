def search_similar_products(query: str, client, cursor, top_k: int = 3):
    """Search for products with similar embeddings to the query"""
    try:
        # Embedding du prompt utilisateur
        response = client.embeddings.create(
            input=query,
            model="text-embedding-3-small"
        )
        vector = response.data[0].embedding

        # Recherche avec cosine similarity (<=>) et cast explicite
        cursor.execute(
            """
            SELECT id, description
            FROM product
            WHERE rag_vector IS NOT NULL
            ORDER BY rag_vector <=> %s::vector
            LIMIT %s;
            """,
            (vector, top_k)
        )
        results = cursor.fetchall()
        
        # Filtrer descriptions vides
        valid_results = []
        for prod_id, description in results:
            if description and description.strip():
                valid_results.append(description)
        
        return valid_results
        
    except Exception as e:
        print(f"Erreur dans search_similar_products: {e}")
        return []