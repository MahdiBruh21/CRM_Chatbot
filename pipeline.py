import os
import psycopg2
from openai import OpenAI, AzureOpenAI
from dotenv import load_dotenv

# --- Charger les variables d'environnement ---
load_dotenv()

# --- Initialiser le client Azure OpenAI ---
client = AzureOpenAI(
                api_key=os.getenv("Embeddings_API_KEY"),
                api_version=os.getenv("api_version"),
                azure_endpoint=os.getenv("endpoint")
            )

# --- Connexion à PostgreSQL ---
conn = psycopg2.connect(
    dbname="crm_project",
    user="postgres",
    password="postgres",
    host="localhost",
    port="5432"
)
cur = conn.cursor()

# --- Récupérer toutes les descriptions de produits ---
cur.execute("SELECT id, description FROM product;")
products = cur.fetchall()

# --- Générer les embeddings et mettre à jour la colonne rag_vector ---
for prod_id, description in products:
    if description:  # Ignorer les descriptions vides
        # Générer l'embedding avec text-embedding-3-small
        response = client.embeddings.create(
            input=description,
            model="text-embedding-3-small"
        )
        vector = response.data[0].embedding

        # Mettre à jour la colonne rag_vector
        cur.execute(
            """
            UPDATE product
            SET rag_vector = %s
            WHERE id = %s;
            """,
            (vector, prod_id)
        )

# --- Commit + fermeture ---
conn.commit()
cur.close()
conn.close()

print("✅ Tous les vecteurs ont été insérés dans la colonne rag_vector avec succès !")
