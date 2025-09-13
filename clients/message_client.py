import json
import time
import socket
from network.protocols import MESSAGE_PROTOCOL, MESSAGE_TYPE_TEXT

class MessageClient:
    def __init__(self, node):
        self.node = node
        self.responses = {}
        self.node.register_handler(MESSAGE_PROTOCOL, self._handle_message_response)
    
    def _handle_message_response(self, data: dict, client_socket: socket.socket, client_address: tuple):
        """Feldolgozza az üzenet válaszüzeneteket"""
        sequence = data.get("in_response_to")
        if sequence is not None:
            self.responses[sequence] = data
    
    def send_message(self, target_name: str, message: str):
        """Üzenet küldése egy node-nak"""
        target_host, target_port = self.node.get_node_by_name(target_name)
        if not target_host or not target_port:
            print(f"Nincs csatlakozva {target_name} node")
            return False
        
        data = {
            "type": MESSAGE_TYPE_TEXT,
            "content": message
        }
        
        success = self.node.send_message(target_host, target_port, MESSAGE_PROTOCOL, data)
        if success:
            print(f"Üzenet elküldve {target_name}-nak")
            return True
        else:
            print(f"Hiba az üzenet küldése során {target_name}-nak")
            return False
    
    def broadcast_message(self, message: str):
        """Üzenet küldése minden node-nak"""
        data = {
            "type": MESSAGE_TYPE_TEXT,
            "content": message
        }
        results = self.node.broadcast_message(MESSAGE_PROTOCOL, data)
        
        success_count = sum(1 for _, _, success in results if success)
        print(f"Üzenet elküldve {success_count} node-nak")
        return success_count > 0
    
    def interactive_mode(self):
        """Interaktív mód a felhasználó számára"""
        print("Üzenet Kliens - Interaktív mód")
        print("Parancsok: send <node> <üzenet>, broadcast <üzenet>, list, exit")
        
        while True:
            try:
                command = input("msg> ").strip()
                if not command:
                    continue
                
                if command == "exit":
                    break
                elif command == "list":
                    print("Csatlakozott node-ok:")
                    for addr, info in self.node.connected_nodes.items():
                        print(f"  {info['name']} ({addr[0]}:{addr[1]})")
                elif command.startswith("send "):
                    parts = command.split(" ", 2)
                    if len(parts) == 3:
                        target_name = parts[1]
                        message = parts[2]
                        self.send_message(target_name, message)
                    else:
                        print("Használat: send <node neve> <üzenet>")
                elif command.startswith("broadcast "):
                    parts = command.split(" ", 1)
                    if len(parts) == 2:
                        message = parts[1]
                        self.broadcast_message(message)
                    else:
                        print("Használat: broadcast <üzenet>")
                else:
                    print("Ismeretlen parancs")
                    
            except Exception as e:
                print(f"Hiba: {e}")