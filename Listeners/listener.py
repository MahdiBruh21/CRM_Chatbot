
import json
import select
import psycopg2
import psycopg2.extensions
from datetime import datetime
import sys
import os
import time
from dotenv import load_dotenv

# Add parent directory to path so we can import our modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from components.database import get_db_connection
from components.models import initialize_models
from flow.flowpipeline import rag_pipeline
from memory_manager.summary_memory import SessionSummaryMemory
from memory_manager.entity_memory import ClientEntityExtractor

class ConversationListener:
    def __init__(self):
        """Initialize the listener with database connections and AI models"""
        load_dotenv()

        # Main connection for LISTEN/NOTIFY
        self.conn = get_db_connection()
        self.conn.set_isolation_level(psycopg2.extensions.ISOLATION_LEVEL_AUTOCOMMIT)

        # Separate connection for data operations
        self.data_conn = get_db_connection()
        self.data_cursor = self.data_conn.cursor()

        # Initialize AI models
        self.client, self.llm = initialize_models()

        # Initialize memory managers
        self.summary_memory = SessionSummaryMemory(self.llm)
        self.entity_extractor = ClientEntityExtractor(self.llm)

        print("🔌 Conversation listener initialized and connected to database.")

    def setup_listener(self):
        """Setup PostgreSQL LISTEN/NOTIFY for conversation changes"""
        cursor = self.conn.cursor()
        cursor.execute("LISTEN conversation_history_changes;")
        print("👂 Listening for conversation history changes...")

        # Verify the table name and structure
        try:
            cursor.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_name = 'conversation_session'")
            columns = cursor.fetchall()
            print(f"✅ Found table 'conversation_session' with columns: {[col[0] for col in columns]}")
        except Exception as e:
            print(f"❌ Error checking table structure: {e}")

    def process_new_message(self, id):
        """Process a new message in the conversation history"""
        try:
            print(f"📝 Processing messages for session ID: {id}")

            # Fetch the latest conversation data using id
            self.data_cursor.execute(
                "SELECT history, summary, client_info, is_rag_processed, session_id FROM conversation_session WHERE id = %s;",
                (id,)
            )
            result = self.data_cursor.fetchone()

            if not result or not result[0]:
                print(f"⚠️ No history found for session ID: {id}")
                return

            history = result[0]
            current_summary = result[1] or ""
            is_rag_processed = result[3]
            session_id = result[4]

            # Skip if already processed by RAG
            if is_rag_processed:
                print(f"⏭️ Session ID {id} (session_id: {session_id}) already processed by RAG, skipping")
                return

            # Handle client_info
            if result[2]:
                if isinstance(result[2], dict):
                    client_info = result[2]
                elif isinstance(result[2], str):
                    try:
                        client_info = json.loads(result[2])
                    except json.JSONDecodeError:
                        client_info = {}
                else:
                    client_info = {}
            else:
                client_info = {}

            print(f"📚 Found {len(history)} messages in history for session_id: {session_id}")

            # Check if the last message is from a user and needs a response
            if history and len(history) > 0 and history[-1]["role"] == "user":
                user_message = history[-1]["content"]
                print(f"📩 New user message: {user_message}")

                # Update memory with conversation history
                memory = self.summary_memory.update_from_history(session_id, history)
                conversation_summary = self.summary_memory.get_summary(session_id)
                print(f"📋 Updated conversation summary: {conversation_summary}")

                # Extract client info from conversation
                updated_client_info = self.entity_extractor.extract_entities(history)

                # Merge new client info with existing info
                for key, value in updated_client_info.items():
                    if value is not None:
                        client_info[key] = value

                print(f"👤 Updated client info: {client_info}")

                # Generate response using RAG pipeline
                response = rag_pipeline(
                    user_message,
                    self.client,
                    self.llm,
                    conversation_summary,
                    client_info
                )

                # Create response object
                chatbot_message = {
                    "role": "chatbot",
                    "content": response,
                    "timestamp": datetime.now().isoformat()
                }

                # Add response to history
                history.append(chatbot_message)

                # Update the database with new history, summary, client info, and is_rag_processed
                self.data_cursor.execute(
                    "UPDATE conversation_session SET history = %s, summary = %s, client_info = %s, is_rag_processed = TRUE WHERE id = %s;",
                    (json.dumps(history), conversation_summary, json.dumps(client_info), id)
                )
                self.data_conn.commit()

                print(f"📤 Response added to session ID {id} (session_id: {session_id}): {response[:50]}...")
                print(f"💾 Updated summary, client info, and is_rag_processed")
            else:
                print(f"⏭️ Last message is not from user or history is empty for session_id: {session_id}")

        except Exception as e:
            print(f"❌ Error processing message for session ID {id}: {e}")
            import traceback
            traceback.print_exc()
            self.data_conn.rollback()

    def start_listening(self):
        """Start the listening loop for conversation changes"""
        self.setup_listener()

        print("🔄 Starting listen loop...")

        while True:
            try:
                if select.select([self.conn], [], [], 5) == ([], [], []):
                    # Timeout, no notifications
                    continue

                self.conn.poll()
                while self.conn.notifies:
                    notify = self.conn.notifies.pop()
                    print(f"📢 Notification received: {notify.channel}, payload: {notify.payload}")

                    payload = {}
                    try:
                        if notify.payload:
                            payload = json.loads(notify.payload)
                    except json.JSONDecodeError:
                        print(f"⚠️ Invalid JSON payload: {notify.payload}")

                    # Try 'id' first, then 'session_id' if 'id' is missing
                    session_id = payload.get('id') or payload.get('session_id')

                    if session_id:
                        self.process_new_message(session_id)
                    else:
                        print(f"⚠️ Missing id in payload: {payload}")
            except Exception as e:
                print(f"❌ Error in listener loop: {e}")
                import traceback
                traceback.print_exc()
                # Brief pause before continuing
                time.sleep(1)

    def cleanup(self):
        """Close connections and cleanup resources"""
        if hasattr(self, 'data_cursor') and self.data_cursor:
            self.data_cursor.close()
        if hasattr(self, 'data_conn') and self.data_conn:
            self.data_conn.close()
        if hasattr(self, 'conn') and self.conn:
            self.conn.close()
        print("🔌 Listener connections closed.")

if __name__ == "__main__":
    try:
        print("🚀 Starting Conversation Listener")
        listener = ConversationListener()
        listener.start_listening()
    except KeyboardInterrupt:
        print("\n⏹️ Stopping listener...")
    except Exception as e:
        print(f"❌ Error in listener: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if 'listener' in locals():
            listener.cleanup()