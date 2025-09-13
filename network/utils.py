import os
import hashlib

def get_file_hash(file_path: str) -> str:
    """Kiszámolja egy fájl MD5 hash-ét"""
    hash_md5 = hashlib.md5()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    except Exception as e:
        print(f"Hiba a hash számítása során: {e}")
        return ""

def ensure_directory_exists(directory: str):
    """Ellenőrzi, hogy a könyvtár létezik-e, ha nem létrehozza"""
    if not os.path.exists(directory):
        os.makedirs(directory)

def split_file(filename: str, chunk_size: int = 1024 * 1024) -> list:
    """Feloszt egy fájlt kisebb részekre"""
    chunks = []
    try:
        with open(filename, 'rb') as f:
            chunk_count = 0
            while True:
                chunk_data = f.read(chunk_size)
                if not chunk_data:
                    break
                chunk_filename = f"{filename}.part{chunk_count:04d}"
                with open(chunk_filename, 'wb') as chunk_file:
                    chunk_file.write(chunk_data)
                chunks.append(chunk_filename)
                chunk_count += 1
    except Exception as e:
        print(f"Hiba a fájl felosztása során: {e}")
    return chunks

def combine_files(chunk_files: list, output_filename: str):
    """Összeállítja a fájlt a részekből"""
    try:
        with open(output_filename, 'wb') as outfile:
            for chunk_file in sorted(chunk_files):
                with open(chunk_file, 'rb') as infile:
                    outfile.write(infile.read())
                # Töröljük az ideiglenes fájlt
                os.remove(chunk_file)
    except Exception as e:
        print(f"Hiba a fájl összeállítása során: {e}")