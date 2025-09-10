from langchain.chat_models.base import BaseChatModel
import json
import re

class ClientEntityExtractor:
    def __init__(self, llm: BaseChatModel):
        """Initialize entity memory with LLM"""
        self.llm = llm
        
    def extract_entities(self, conversation_history):
        """Extract client information from conversation history"""
        # Default empty client info
        client_info = {
            "clientId": None,
            "clientAddress": None,
            "clientComplaint": None,
            "clientPhoneNumber": None
        }
        
        # Join all messages for context
        full_conversation = "\n".join([f"{msg['role']}: {msg['content']}" for msg in conversation_history])
        
        # Use LLM to extract entities
        extraction_prompt = f"""
        Based on this conversation, extract the following client information if present:
        - Client ID/Name
        - Client Address
        - Client Complaint or Issue
        - Client Phone Number
        
        Conversation:
        {full_conversation}
        
        Respond in JSON format with these fields: clientId, clientAddress, clientComplaint, clientPhoneNumber.
        Leave fields as null if the information is not present.
        """
        
        try:
            # Get LLM response for entity extraction
            response = self.llm.invoke(extraction_prompt)
            
            # Try to extract JSON from response
            json_match = re.search(r'```json\n(.*?)\n```', response, re.DOTALL)
            if json_match:
                extracted_json = json_match.group(1)
                extracted_entities = json.loads(extracted_json)
                
                # Update client info with extracted entities
                for key in client_info:
                    if key in extracted_entities and extracted_entities[key]:
                        client_info[key] = extracted_entities[key]
                        
            else:
                # Try direct JSON parsing if no code block
                try:
                    extracted_entities = json.loads(response)
                    for key in client_info:
                        if key in extracted_entities and extracted_entities[key]:
                            client_info[key] = extracted_entities[key]
                except:
                    # Fallback to regex extraction
                    if not client_info["clientPhoneNumber"]:
                        phone_match = re.search(r'(\+?[\d\s]{8,})', full_conversation)
                        if phone_match:
                            client_info["clientPhoneNumber"] = phone_match.group(1).strip()
                    
                    # Basic address detection
                    address_indicators = ["live in", "address is", "located in"]
                    for indicator in address_indicators:
                        if indicator in full_conversation.lower():
                            address_context = full_conversation.lower().split(indicator)[1].split("\n")[0]
                            if address_context and len(address_context) < 100:
                                client_info["clientAddress"] = address_context.strip()
                                break
        
        except Exception as e:
            print(f"Entity extraction error: {e}")
            
        # Use phone number from session ID as fallback
        if not client_info["clientPhoneNumber"]:
            for msg in conversation_history:
                if "session_id" in msg and "FACEBOOK:" in msg["session_id"]:
                    parts = msg["session_id"].split(":")
                    if len(parts) > 1:
                        client_info["clientPhoneNumber"] = parts[1]
                        break
                        
        return client_info