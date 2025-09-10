from dotenv import load_dotenv
import os
from components.models import initialize_models
from Listeners.listener import ConversationListener

def main():
    """Initialize and start the conversation agent"""
    load_dotenv()
    
    print("🚀 Starting Bradai Conversation Agent")
    print("👂 Initializing listener for database changes...")
    
    try:
        listener = ConversationListener()
        listener.start_listening()
    except KeyboardInterrupt:
        print("\n⏹️ Stopping agent...")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        if 'listener' in locals():
            listener.cleanup()

if __name__ == "__main__":
    main()