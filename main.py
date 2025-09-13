#!/usr/bin/env python3
import argparse
import sys
import os
import threading
import time

# Importáljuk a hálózati moduljainkat
from network.core import NetworkNode
from services.ftp_service import FTPService
from services.message_service import MessageService
from services.discovery_service import DiscoveryService
from clients.ftp_client import FTPClient
from clients.message_client import MessageClient

def main():
    parser = argparse.ArgumentParser(description="Peer-to-Peer ARPANET-szerű kommunikációs rendszer")
    parser.add_argument("--name", required=True, help="A node egyedi neve")
    parser.add_argument("--host", default="0.0.0.0", help="A hoszt címe")
    parser.add_argument("--port", type=int, default=8000, help="A port száma")
    parser.add_argument("--discovery-port", type=int, default=8001, help="A discovery port száma")
    parser.add_argument("--discovery-broadcast", default="255.255.255.255", help="Broadcast cím discovery-hoz")
    parser.add_argument("--connect", help="Csatlakozás egy node-hoz (host:port formátumban)")
    parser.add_argument("--ftp-dir", default="ftp_data", help="FTP szolgáltatás könyvtára")
    
    args = parser.parse_args()
    
    # Node létrehozása
    node = NetworkNode(args.name, args.host, args.port)
    node.start()
    
    # Szolgáltatások indítása
    ftp_service = FTPService(node, args.ftp_dir)
    message_service = MessageService(node)
    discovery_service = DiscoveryService(node, args.discovery_port, args.discovery_broadcast)
    
    # Kliensek
    ftp_client = FTPClient(node)
    message_client = MessageClient(node)
    
    # Csatlakozás másik node-hoz, ha megadták
    if args.connect:
        try:
            target_host, target_port = args.connect.split(":")
            node.connect_to_node(target_host, int(target_port))
            print(f"Csatlakozva: {target_host}:{target_port}")
        except:
            print("Hibás csatlakozási formátum. Használd: host:port")
    
    print(f"{args.name} node elindult {args.host}:{args.port}")
    print("Parancsok:")
    print("  list - Csatlakozott node-ok listázása")
    print("  connect <host> <port> - Csatlakozás egy node-hoz")
    print("  send <node> <üzenet> - Üzenet küldése egy node-nak")
    print("  broadcast <üzenet> - Üzenet küldése minden node-nak")
    print("  ftp - FTP kliens indítása")
    print("  msg - Üzenetkliens indítása")
    print("  exit - Kilépés")
    
    try:
        while True:
            command = input(">> ").strip()
            if command == "exit":
                break
            elif command == "list":
                print("Csatlakozott node-ok:")
                for addr, info in node.connected_nodes.items():
                    print(f"  {info['name']} ({addr[0]}:{addr[1]})")
            elif command.startswith("connect "):
                parts = command.split()
                if len(parts) == 3:
                    target_host = parts[1]
                    target_port = int(parts[2])
                    node.connect_to_node(target_host, target_port)
                else:
                    print("Használat: connect <host> <port>")
            elif command.startswith("send "):
                parts = command.split(" ", 2)
                if len(parts) == 3:
                    target_name = parts[1]
                    message = parts[2]
                    message_service.send_message_to_node(target_name, message)
                else:
                    print("Használat: send <node neve> <üzenet>")
            elif command.startswith("broadcast "):
                parts = command.split(" ", 1)
                if len(parts) == 2:
                    message = parts[1]
                    message_service.broadcast_message(message)
                else:
                    print("Használat: broadcast <üzenet>")
            elif command == "ftp":
                ftp_client.interactive_mode()
            elif command == "msg":
                message_client.interactive_mode()
            else:
                print("Ismeretlen parancs")
                
    except KeyboardInterrupt:
        print("\nLeállítás...")
    finally:
        discovery_service.stop()
        node.stop()

if __name__ == "__main__":
    main()