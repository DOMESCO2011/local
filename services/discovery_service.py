import socket
import json
import threading
import time
from network.protocols import NETWORK_PROTOCOL, NETWORK_DISCOVERY

class DiscoveryService:
    def __init__(self, node, discovery_port: int = 8001, broadcast_addr: str = "255.255.255.255"):
        self.node = node
        self.discovery_port = discovery_port
        self.broadcast_addr = broadcast_addr
        self.running = False
        self.broadcast_socket = None
        self.listen_socket = None
        
    def start(self):
        """Elindítja a discovery szolgáltatást"""
        self.running = True
        
        # Broadcast socket létrehozása
        self.broadcast_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.broadcast_socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        
        # Listen socket létrehozása
        self.listen_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.listen_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.listen_socket.bind(('0.0.0.0', self.discovery_port))
        
        # Szálak indítása
        broadcast_thread = threading.Thread(target=self._broadcast_loop)
        broadcast_thread.daemon = True
        broadcast_thread.start()
        
        listen_thread = threading.Thread(target=self._listen_loop)
        listen_thread.daemon = True
        listen_thread.start()
        
        print(f"Discovery szolgáltatás elindult (port: {self.discovery_port})")
    
    def stop(self):
        """Leállítja a discovery szolgáltatást"""
        self.running = False
        if self.broadcast_socket:
            self.broadcast_socket.close()
        if self.listen_socket:
            self.listen_socket.close()
    
    def _broadcast_loop(self):
        """Rendszeresen broadcastolja a node információt"""
        while self.running:
            try:
                discovery_data = {
                    "protocol": NETWORK_DISCOVERY,
                    "node_name": self.node.name,
                    "host": self.node.host,
                    "port": self.node.port,
                    "timestamp": time.time()
                }
                
                message = json.dumps(discovery_data).encode('utf-8')
                self.broadcast_socket.sendto(message, (self.broadcast_addr, self.discovery_port))
                
                time.sleep(5)  # 5 másodpercenként broadcast
                
            except Exception as e:
                print(f"Hiba a broadcast során: {e}")
                time.sleep(1)
    
    def _listen_loop(self):
        """Figyeli a discovery üzeneteket"""
        while self.running:
            try:
                data, addr = self.listen_socket.recvfrom(1024)
                discovery_data = json.loads(data.decode('utf-8'))
                
                if discovery_data.get("protocol") == NETWORK_DISCOVERY:
                    node_name = discovery_data.get("node_name")
                    host = discovery_data.get("host")
                    port = discovery_data.get("port")
                    
                    # Ne kapcsolódjunk saját magunkhoz
                    if node_name != self.node.name and (host, port) not in self.node.connected_nodes:
                        print(f"Discovery: Új node felfedezve: {node_name} ({host}:{port})")
                        # Csatlakozás az új node-hoz
                        self.node.connect_to_node(host, port)
                
            except Exception as e:
                if self.running:
                    print(f"Hiba a discovery figyelése során: {e}")