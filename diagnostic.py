import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

def diagnose_database():
    """Diagnostic complet de la base de données"""
    try:
        # Connexion
        print("🔌 Connexion à la base de données...")
        conn = psycopg2.connect(
            dbname="crm_project",
            user="postgres",
            password="postgres",
            host="localhost",
            port="5432"
        )
        cur = conn.cursor()
        print("✅ Connexion réussie")
        
        # Vérifier la structure de la table
        print("\n📋 Structure de la table 'product':")
        cur.execute("""
            SELECT column_name, data_type, is_nullable 
            FROM information_schema.columns 
            WHERE table_name = 'product'
            ORDER BY ordinal_position;
        """)
        columns = cur.fetchall()
        for col_name, data_type, nullable in columns:
            print(f"  - {col_name}: {data_type} ({'NULL' if nullable == 'YES' else 'NOT NULL'})")
        
        # Statistiques générales
        print("\n📊 Statistiques des produits:")
        cur.execute("SELECT COUNT(*) FROM product;")
        total_products = cur.fetchone()[0]
        print(f"  - Total produits: {total_products}")
        
        cur.execute("SELECT COUNT(*) FROM product WHERE description IS NOT NULL AND description != '';")
        products_with_desc = cur.fetchone()[0]
        print(f"  - Avec description: {products_with_desc}")
        
        cur.execute("SELECT COUNT(*) FROM product WHERE rag_vector IS NOT NULL;")
        products_with_vectors = cur.fetchone()[0]
        print(f"  - Avec vecteurs RAG: {products_with_vectors}")
        
        # Exemples de produits
        print("\n📦 Exemples de produits:")
        cur.execute("""
            SELECT id, description, 
                   CASE WHEN rag_vector IS NOT NULL THEN 'OUI' ELSE 'NON' END as has_vector
            FROM product 
            WHERE description IS NOT NULL 
            LIMIT 5;
        """)
        examples = cur.fetchall()
        for prod_id, desc, has_vector in examples:
            print(f"  ID {prod_id}: {desc[:50]}... (Vecteur: {has_vector})")
        
        # Vérifier les vecteurs
        if products_with_vectors > 0:
            print("\n🔍 Analyse des vecteurs:")
            cur.execute("SELECT array_length(rag_vector, 1) FROM product WHERE rag_vector IS NOT NULL LIMIT 1;")
            vector_dim = cur.fetchone()[0]
            print(f"  - Dimension des vecteurs: {vector_dim}")
        
        conn.close()
        print("\n✅ Diagnostic terminé")
        
    except Exception as e:
        print(f"❌ Erreur lors du diagnostic: {e}")

if __name__ == "__main__":
    diagnose_database()
