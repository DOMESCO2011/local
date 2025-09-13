import os
import json
import socket
from network.protocols import FTP_PROTOCOL, FTP_COMMAND_LIST, FTP_COMMAND_GET, FTP_COMMAND_PUT, FTP_COMMAND_DELETE
from network.protocols import FTP_RESPONSE_SUCCESS, FTP_RESPONSE_ERROR
from network.utils import ensure_directory_exists, get_file_hash

class FTPService:
    def __init__(self, node, data_dir: str = "ftp_data"):
        self.node = node
        self.data_dir = data_dir
        ensure_directory_exists(data_dir)
        self.node.register_handler(FTP_PROTOCOL, self._handle_ftp_message)
        self.node.register_handler("hello", self._handle_hello)
    
    def _handle_hello(self, data: dict, client_socket: socket.socket, client_address: tuple):
        """Feldolgozza a hello üzeneteket (név csere)"""
        node_name = data.get("node_name")
        if node_name and client_address:
            with self.node.lock:
                if client_address in self.node.connected_nodes:
                    self.node.connected_nodes[client_address]["name"] = node_name
                    print(f"Node neve frissítve: {client_address} -> {node_name}")
    
    def _handle_ftp_message(self, data: dict, client_socket: socket.socket, client_address: tuple):
        """Feldolgozza az FTP üzeneteket"""
        command = data["data"].get("command")
        filename = data["data"].get("filename")
        file_data = data["data"].get("file_data")
        
        response = {"status": FTP_RESPONSE_ERROR, "message": "Ismeretlen parancs"}
        
        if command == FTP_COMMAND_LIST:
            try:
                files = os.listdir(self.data_dir)
                file_info = []
                for file in files:
                    file_path = os.path.join(self.data_dir, file)
                    if os.path.isfile(file_path):
                        file_info.append({
                            "name": file,
                            "size": os.path.getsize(file_path),
                            "modified": os.path.getmtime(file_path),
                            "hash": get_file_hash(file_path)
                        })
                response = {
                    "status": FTP_RESPONSE_SUCCESS, 
                    "files": file_info
                }
            except Exception as e:
                response = {"status": FTP_RESPONSE_ERROR, "message": str(e)}
        
        elif command == FTP_COMMAND_GET and filename:
            try:
                file_path = os.path.join(self.data_dir, filename)
                if os.path.exists(file_path) and os.path.isfile(file_path):
                    with open(file_path, 'rb') as f:
                        file_content = f.read()
                    
                    response = {
                        "status": FTP_RESPONSE_SUCCESS,
                        "filename": filename,
                        "file_data": file_content.hex(),  # Hex formátumban küldjük
                        "file_size": len(file_content),
                        "file_hash": get_file_hash(file_path)
                    }
                else:
                    response = {"status": FTP_RESPONSE_ERROR, "message": "A fájl nem található"}
            except Exception as e:
                response = {"status": FTP_RESPONSE_ERROR, "message": str(e)}
        
        elif command == FTP_COMMAND_PUT and filename and file_data:
            try:
                file_path = os.path.join(self.data_dir, filename)
                file_bytes = bytes.fromhex(file_data)
                
                with open(file_path, 'wb') as f:
                    f.write(file_bytes)
                
                response = {
                    "status": FTP_RESPONSE_SUCCESS,
                    "message": "A fájl sikeresen feltöltve",
                    "filename": filename,
                    "file_size": len(file_bytes),
                    "file_hash": get_file_hash(file_path)
                }
            except Exception as e:
                response = {"status": FTP_RESPONSE_ERROR, "message": str(e)}
        
        elif command == FTP_COMMAND_DELETE and filename:
            try:
                file_path = os.path.join(self.data_dir, filename)
                if os.path.exists(file_path) and os.path.isfile(file_path):
                    os.remove(file_path)
                    response = {"status": FTP_RESPONSE_SUCCESS, "message": "A fájl sikeresen törölve"}
                else:
                    response = {"status": FTP_RESPONSE_ERROR, "message": "A fájl nem található"}
            except Exception as e:
                response = {"status": FTP_RESPONSE_ERROR, "message": str(e)}
        
        # Válasz küldése
        response_message = {
            "protocol": FTP_PROTOCOL,
            "in_response_to": data.get("sequence"),
            "data": response
        }
        
        try:
            client_socket.sendall((json.dumps(response_message) + '\n').encode('utf-8'))
        except Exception as e:
            print(f"Hiba a válasz küldése során: {e}")