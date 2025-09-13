import os

def create_structure(structure: str, base_path="."):
    """
    Tree-szerű szöveg alapján létrehozza a könyvtár- és fájlstruktúrát.
    """
    lines = structure.strip().splitlines()

    for line in lines:
        # Tisztítsuk meg a "grafikus" karaktereket
        clean = line.lstrip(" │├└─")
        clean = clean.strip()
        if not clean:
            continue

        # Teljes útvonal
        path = os.path.join(base_path, clean)

        if clean.endswith("/"):  # könyvtár
            os.makedirs(path, exist_ok=True)
        else:  # fájl
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                pass  # üres fájl


if __name__ == "__main__":
    input_structure = """
local_arpanet/
├── main.py
├── network/
│   ├── __init__.py
│   ├── core.py
│   ├── protocols.py
│   └── utils.py
├── services/
│   ├── __init__.py
│   ├── ftp_service.py
│   ├── message_service.py
│   └── discovery_service.py
└── clients/
    ├── __init__.py
    ├── ftp_client.py
    └── message_client.py
"""

    create_structure(input_structure)
    print("Struktúra elkészült ✅")
