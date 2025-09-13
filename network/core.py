import socket
import threading
import json
import time
from typing import Dict, List, Callable, Any

class NetworkNode:
    def __init__(self, name: str, host: str, port: int):
        self.name = name
        self.host = host
        self.port = port
        self.connected_nodes = {}  # Csatlakoztatott node-ok: {(host, port): {"socket": socket, "name": name}}
        self.message_handlers = {}
        self.running = False
        self.server_socket = None
        self.sequence_number = 0
        self.lock = threading.Lock()
        
    def start(self):
        """Elindítja a node-ot és várja a kapcsolatokat"""
        self.running = True
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)
        
        # Szál a bejövő kapcsolatok kezelésére
        accept_thread = threading.Thread(target=self._accept_connections)
        accept_thread.daemon = True
        accept_thread.start()
        
    def stop(self):
        """Leállítja a node-ot"""
        self.running = False
        if self.server_socket:
            self.server_socket.close()
        with self.lock:
            for node_info in self.connected_nodes.values():
                node_info["socket"].close()
            self.connected_nodes.clear()
    
    def _accept_connections(self):
        """Fogadja a bejövő kapcsolatokat"""
        while self.running:
            try:
                client_socket, client_address = self.server_socket.accept()
                print(f"Kapcsolat érkezett: {client_address}")
                
                # Szál az üzenetek fogadására
                receive_thread = threading.Thread(
                    target=self._receive_messages, 
                    args=(client_socket, client_address)
                )
                receive_thread.daemon = True
                receive_thread.start()
                
            except Exception as e:
                if self.running:
                    print(f"Hiba a kapcsolat fogadásakor: {e}")
    
    def _receive_messages(self, client_socket: socket.socket, client_address: tuple):
        """Fogadja az üzeneteket egy adott kapcsolatról"""
        buffer = ""
        while self.running:
            try:
                data = client_socket.recv(1024).decode('utf-8')
                if not data:
                    break
                
                buffer += data
                while '\n' in buffer:
                    message, buffer = buffer.split('\n', 1)
                    self._process_message(message, client_socket, client_address)
                    
            except Exception as e:
                print(f"Hiba az üzenet fogadásakor: {e}")
                break
        
        print(f"Kapcsolat megszűnt: {client_address}")
        # Eltávolítjuk a node-ot a listából
        with self.lock:
            for addr, info in list(self.connected_nodes.items()):
                if info["socket"] == client_socket:
                    del self.connected_nodes[addr]
                    break
        client_socket.close()
    
    def _process_message(self, message: str, client_socket: socket.socket, client_address: tuple):
        """Feldolgozza a bejövő üzeneteket"""
        try:
            data = json.loads(message)
            protocol = data.get("protocol", "unknown")
            handler = self.message_handlers.get(protocol)
            
            if handler:
                handler(data, client_socket, client_address)
            else:
                print(f"Ismeretlen protokoll: {protocol}, üzenet: {data}")
                
        except json.JSONDecodeError:
            print(f"Érvénytelen JSON üzenet: {message}")
    
    def connect_to_node(self, host: str, port: int):
        """Csatlakozik egy másik node-hoz"""
        try:
            if (host, port) in self.connected_nodes:
                print(f"Már csatlakozva van ehhez a node-hoz: {host}:{port}")
                return
            
            node_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            node_socket.connect((host, port))
            
            # Elküldjük a nevünket a csatlakozás után
            hello_msg = {
                "protocol": "hello",
                "node_name": self.name,
                "timestamp": time.time()
            }
            node_socket.sendall((json.dumps(hello_msg) + '\n').encode('utf-8'))
            
            with self.lock:
                self.connected_nodes[(host, port)] = {
                    "socket": node_socket,
                    "name": f"unknown_{host}:{port}"  # Ideiglenes név, amíg nem kapunk hellot
                }
            
            # Szál az üzenetek fogadására
            receive_thread = threading.Thread(
                target=self._receive_messages, 
                args=(node_socket, (host, port))
            )
            receive_thread.daemon = True
            receive_thread.start()
            
            print(f"Sikeresen csatlakozva: {host}:{port}")
            
        except Exception as e:
            print(f"Hiba a csatlakozás során {host}:{port} - {e}")
    
    def send_message(self, target_host: str, target_port: int, protocol: str, data: dict):
        """Üzenetet küld egy másik node-nak"""
        try:
            with self.lock:
                if (target_host, target_port) not in self.connected_nodes:
                    print(f"Nincs kapcsolat a node-dal: {target_host}:{target_port}")
                    return False
                
                node_info = self.connected_nodes[(target_host, target_port)]
            
            message_data = {
                "protocol": protocol,
                "source": f"{self.host}:{self.port}",
                "source_name": self.name,
                "destination": f"{target_host}:{target_port}",
                "timestamp": time.time(),
                "sequence": self.sequence_number,
                "data": data
            }
            
            self.sequence_number += 1
            
            node_socket = node_info["socket"]
            node_socket.sendall((json.dumps(message_data) + '\n').encode('utf-8'))
            return True
            
        except Exception as e:
            print(f"Hiba az üzenet küldése során: {e}")
            # Eltávolítjuk a node-ot, ha a kapcsolat megszakadt
            with self.lock:
                if (target_host, target_port) in self.connected_nodes:
                    del self.connected_nodes[(target_host, target_port)]
            return False
    
    def broadcast_message(self, protocol: str, data: dict):
        """Üzenetet küld az összes csatlakoztatott node-nak"""
        results = []
        with self.lock:
            nodes_to_send = list(self.connected_nodes.keys())
        
        for target_host, target_port in nodes_to_send:
            success = self.send_message(target_host, target_port, protocol, data)
            results.append((target_host, target_port, success))
        
        return results
    
    def register_handler(self, protocol: str, handler: Callable[[dict, socket.socket, tuple], None]):
        """Regisztrál egy üzenetkezelőt egy adott protokollhoz"""
        self.message_handlers[protocol] = handler
    
    def get_node_by_name(self, node_name: str):
        """Visszaadja a node címét a neve alapján"""
        with self.lock:
            for (host, port), info in self.connected_nodes.items():
                if info["name"] == node_name:
                    return host, port
        return None, None