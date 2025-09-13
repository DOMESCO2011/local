import os
import json
import time
import socket
from network.protocols import FTP_PROTOCOL, FTP_COMMAND_LIST, FTP_COMMAND_GET, FTP_COMMAND_PUT, FTP_COMMAND_DELETE
from network.protocols import FTP_RESPONSE_SUCCESS, FTP_RESPONSE_ERROR
from network.utils import ensure_directory_exists

class FTPClient:
    def __init__(self, node):
        self.node = node
        self.responses = {}
        self.node.register_handler(FTP_PROTOCOL, self._handle_ftp_response)
    
    def _handle_ftp_response(self, data: dict, client_socket: socket.socket, client_address: tuple):
        """Feldolgozza az FTP válaszüzeneteket"""
        sequence = data.get("in_response_to")
        if sequence is not None:
            self.responses[sequence] = data
    
    def _send_command_and_wait(self, target_name: str, command: str, filename: str = None, file_data: str = None, timeout: int = 5):
        """Parancs küldése és várakozás a válaszra"""
        target_host, target_port = self.node.get_node_by_name(target_name)
        if not target_host or not target_port:
            print(f"Nincs csatlakozva {target_name} node")
            return None
        
        # Elküldjük a parancsot
        data = {
            "command": command,
            "filename": filename,
            "file_data": file_data
        }
        
        sequence_before = self.node.sequence_number
        success = self.node.send_message(target_host, target_port, FTP_PROTOCOL, data)
        
        if not success:
            print("Hiba a parancs küldése során")
            return None
        
        # Várakozás a válaszra
        start_time = time.time()
        while time.time() - start_time < timeout:
            if sequence_before in self.responses:
                response = self.responses.pop(sequence_before)
                return response
            time.sleep(0.1)
        
        print("Időtúllépés a válaszra várás közben")
        return None
    
    def list_files(self, target_name: str):
        """Listázzuk a fájlokat a cél node-on"""
        response = self._send_command_and_wait(target_name, FTP_COMMAND_LIST)
        if response and response.get("data", {}).get("status") == FTP_RESPONSE_SUCCESS:
            files = response["data"].get("files", [])
            print(f"\nFájlok {target_name} node-on:")
            for file in files:
                print(f"  {file['name']} ({file['size']} bájt)")
        else:
            error_msg = response["data"].get("message", "Ismeretlen hiba") if response else "Nincs válasz"
            print(f"Hiba a fájllista lekérése során: {error_msg}")
    
    def download_file(self, target_name: str, filename: str, local_path: str = None):
        """Fájl letöltése a cél node-ról"""
        if local_path is None:
            local_path = filename
        
        response = self._send_command_and_wait(target_name, FTP_COMMAND_GET, filename)
        if response and response.get("data", {}).get("status") == FTP_RESPONSE_SUCCESS:
            file_data_hex = response["data"].get("file_data")
            if file_data_hex:
                try:
                    file_data = bytes.fromhex(file_data_hex)
                    ensure_directory_exists(os.path.dirname(local_path) or ".")
                    
                    with open(local_path, 'wb') as f:
                        f.write(file_data)
                    
                    print(f"A fájl sikeresen letöltve: {local_path}")
                    return True
                except Exception as e:
                    print(f"Hiba a fájl mentése során: {e}")
            else:
                print("Nincs fájl adat a válaszban")
        else:
            error_msg = response["data"].get("message", "Ismeretlen hiba") if response else "Nincs válasz"
            print(f"Hiba a fájl letöltése során: {error_msg}")
        
        return False
    
    def upload_file(self, target_name: str, local_path: str, remote_filename: str = None):
        """Fájl feltöltése a cél node-ra"""
        if not os.path.exists(local_path):
            print("A fájl nem található")
            return False
        
        if remote_filename is None:
            remote_filename = os.path.basename(local_path)
        
        try:
            with open(local_path, 'rb') as f:
                file_data = f.read()
            
            response = self._send_command_and_wait(target_name, FTP_COMMAND_PUT, remote_filename, file_data.hex())
            if response and response.get("data", {}).get("status") == FTP_RESPONSE_SUCCESS:
                print(f"A fájl sikeresen feltöltve: {remote_filename}")
                return True
            else:
                error_msg = response["data"].get("message", "Ismeretlen hiba") if response else "Nincs válasz"
                print(f"Hiba a fájl feltöltése során: {error_msg}")
        
        except Exception as e:
            print(f"Hiba a fájl olvasása során: {e}")
        
        return False
    
    def delete_file(self, target_name: str, filename: str):
        """Fájl törlése a cél node-ról"""
        response = self._send_command_and_wait(target_name, FTP_COMMAND_DELETE, filename)
        if response and response.get("data", {}).get("status") == FTP_RESPONSE_SUCCESS:
            print(f"A fájl sikeresen törölve: {filename}")
            return True
        else:
            error_msg = response["data"].get("message", "Ismeretlen hiba") if response else "Nincs válasz"
            print(f"Hiba a fájl törlése során: {error_msg}")
            return False
    
    def interactive_mode(self):
        """Interaktív mód a felhasználó számára"""
        print("FTP Kliens - Interaktív mód")
        print("Először válaszd ki a célszervert (list parancs a node-ok listázásához)")
        
        target_name = None
        
        while True:
            try:
                if target_name:
                    prompt = f"ftp({target_name})> "
                else:
                    prompt = "ftp> "
                
                command = input(prompt).strip()
                if not command:
                    continue
                
                parts = command.split()
                cmd = parts[0].lower()
                
                if cmd == "exit":
                    break
                elif cmd == "list":
                    print("Csatlakozott node-ok:")
                    for addr, info in self.node.connected_nodes.items():
                        print(f"  {info['name']} ({addr[0]}:{addr[1]})")
                elif cmd == "select" and len(parts) >= 2:
                    new_target = parts[1]
                    # Ellenőrizzük, hogy létezik-e ilyen node
                    if any(info["name"] == new_target for info in self.node.connected_nodes.values()):
                        target_name = new_target
                        print(f"Cél node beállítva: {target_name}")
                    else:
                        print(f"Nincs csatlakozva {new_target} node")
                elif cmd == "ls" and target_name:
                    self.list_files(target_name)
                elif cmd == "get" and len(parts) >= 2 and target_name:
                    filename = parts[1]
                    local_name = parts[2] if len(parts) >= 3 else filename
                    self.download_file(target_name, filename, local_name)
                elif cmd == "put" and len(parts) >= 2 and target_name:
                    local_path = parts[1]
                    remote_name = parts[2] if len(parts) >= 3 else None
                    self.upload_file(target_name, local_path, remote_name)
                elif cmd == "delete" and len(parts) >= 2 and target_name:
                    filename = parts[1]
                    self.delete_file(target_name, filename)
                else:
                    if not target_name:
                        print("Először válassz célszervert a 'select <node név>' paranccsal")
                    else:
                        print("Ismeretlen parancs")
                    
            except Exception as e:
                print(f"Hiba: {e}")