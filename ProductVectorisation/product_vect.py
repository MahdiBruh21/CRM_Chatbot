import psycopg2
import os
from dotenv import load_dotenv
from langchain_openai import AzureOpenAIEmbeddings

# --- Charger les variables d'environnement (.env) ---
load_dotenv()

# --- Initialiser le modèle d'embeddings via Azure OpenAI ---
embedding_model2 = AzureOpenAIEmbeddings(
    model="text-embedding-3-small",
    deployment="text-embedding-3-small",
    api_version="2024-02-01",
    azure_endpoint=os.getenv("endpoint"),
    api_key=os.getenv("Embeddings_API_KEY"),
)

# --- Connexion PostgreSQL ---
conn = psycopg2.connect(
    dbname="crm_project",   # adapte si besoin
    user="postgres",
    password="postgres",
    host="localhost",
    port="5432"
)
cur = conn.cursor()

# --- Récupérer les descriptions ---
cur.execute("SELECT id, description FROM product;")
rows = cur.fetchall()

# --- Générer embeddings et mettre à jour ---
for prod_id, description in rows:
    if description:
        vec = embedding_model2.embed_query(description)

        # Mettre à jour la colonne rag_vector
        cur.execute(
            "UPDATE product SET rag_vector = %s WHERE id = %s;",
            (vec, prod_id)
        )

# --- Commit + fermeture ---
conn.commit()
cur.close()
conn.close()
print("✅ Vecteurs insérés dans rag_vector avec Azure OpenAI !")
