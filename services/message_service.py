import json
import socket
import time
from network.protocols import MESSAGE_PROTOCOL, MESSAGE_TYPE_TEXT

class MessageService:
    def __init__(self, node):
        self.node = node
        self.messages = []  # Üzenetek tárolása
        self.node.register_handler(MESSAGE_PROTOCOL, self._handle_message)
    
    def _handle_message(self, data: dict, client_socket: socket.socket, client_address: tuple):
        """Feldolgozza az üzeneteket"""
        message_type = data["data"].get("type")
        content = data["data"].get("content")
        sender = data.get("source_name", "Ismeretlen")
        
        if message_type == MESSAGE_TYPE_TEXT:
            # Üzenet tárolása
            message_entry = {
                "sender": sender,
                "content": content,
                "timestamp": data.get("timestamp", time.time()),
                "type": MESSAGE_TYPE_TEXT
            }
            self.messages.append(message_entry)
            
            print(f"\nÜzenet érkezett {sender}-től: {content}")
            print(">> ", end="", flush=True)
            
            # Visszaigazolás küldése
            response = {
                "status": "success",
                "message": "Üzenet fogadva"
            }
        else:
            response = {
                "status": "error",
                "message": "Ismeretlen üzenet típus"
            }
        
        # Válasz küldése
        response_message = {
            "protocol": MESSAGE_PROTOCOL,
            "in_response_to": data.get("sequence"),
            "data": response
        }
        
        try:
            client_socket.sendall((json.dumps(response_message) + '\n').encode('utf-8'))
        except Exception as e:
            print(f"Hiba a válasz küldése során: {e}")
    
    def send_message_to_node(self, target_name: str, message: str):
        """Üzenetet küld egy adott node-nak"""
        target_host, target_port = self.node.get_node_by_name(target_name)
        if target_host and target_port:
            data = {
                "type": MESSAGE_TYPE_TEXT,
                "content": message
            }
            success = self.node.send_message(target_host, target_port, MESSAGE_PROTOCOL, data)
            if success:
                print(f"Üzenet elküldve {target_name}-nak")
            else:
                print(f"Hiba az üzenet küldése során {target_name}-nak")
        else:
            print(f"Nincs csatlakozva {target_name} node")
    
    def broadcast_message(self, message: str):
        """Üzenetet küld minden csatlakozott node-nak"""
        data = {
            "type": MESSAGE_TYPE_TEXT,
            "content": message
        }
        results = self.node.broadcast_message(MESSAGE_PROTOCOL, data)
        
        success_count = sum(1 for _, _, success in results if success)
        print(f"Üzenet elküldve {success_count} node-nak")