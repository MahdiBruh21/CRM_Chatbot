import psycopg2
from dotenv import load_dotenv
import os

def get_db_connection():
    """Create and return a PostgreSQL database connection"""
    load_dotenv()
    
    conn = psycopg2.connect(
        dbname=os.getenv("DB_NAME", "crm_project"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "postgres"),
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432")
    )
    return conn