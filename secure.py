import os
import hashlib
from datetime import datetime
from tkinter import Tk, filedialog, simpledialog
from azure.storage.blob import BlobServiceClient
from Crypto.Cipher import AES, PKCS1_OAEP
from Crypto.PublicKey import RSA
from Crypto.Protocol.KDF import PBKDF2
import mysql.connector

# 🔐 Azure Config
connection_string = os.getenv("AZURE_CONNECTION_STRING", "")
container_name = os.getenv("AZURE_CONTAINER_NAME", "evidence")

# 🗄️ MySQL Config
db = mysql.connector.connect(
    host=os.getenv("MYSQL_HOST", "localhost"),
    user=os.getenv("MYSQL_USER", "root"),
    password=os.getenv("MYSQL_PASSWORD", ""),
    database=os.getenv("MYSQL_DATABASE", "evidence_db")
)
cursor = db.cursor()

# 🔑 Password key
def get_key(password):
    return PBKDF2(password, b'salt123', dkLen=32)

# 🔑 Generate RSA keys
def generate_keys():
    if not os.path.exists("private.pem"):
        key = RSA.generate(2048)
        with open("private.pem", "wb") as f:
            f.write(key.export_key())
        with open("public.pem", "wb") as f:
            f.write(key.publickey().export_key())

# 🔍 Generate SHA-256 hash
def generate_hash(file_path):
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)
    return sha256.hexdigest()

# 🔗 Get previous hash
def get_last_hash():
    cursor.execute("SELECT current_hash FROM evidence_records ORDER BY id DESC LIMIT 1")
    result = cursor.fetchone()
    return result[0] if result else "0"

# 🔐 Encrypt file
def encrypt_file(file_path, password):
    with open("public.pem", "rb") as f:
        public_key = RSA.import_key(f.read())

    aes_key = get_key(password)
    cipher = AES.new(aes_key, AES.MODE_EAX)

    with open(file_path, "rb") as f:
        data = f.read()

    ciphertext, tag = cipher.encrypt_and_digest(data)

    cipher_rsa = PKCS1_OAEP.new(public_key)
    enc_key = cipher_rsa.encrypt(aes_key)

    enc_file = file_path + ".enc"

    with open(enc_file, "wb") as f:
        f.write(len(enc_key).to_bytes(2, 'big'))
        f.write(enc_key)
        f.write(cipher.nonce)
        f.write(tag)
        f.write(ciphertext)

    return enc_file

# 🔓 Decrypt file
def decrypt_file(file_path, password):
    with open("private.pem", "rb") as f:
        private_key = RSA.import_key(f.read())

    with open(file_path, "rb") as f:
        key_len = int.from_bytes(f.read(2), 'big')
        enc_key = f.read(key_len)
        nonce = f.read(16)
        tag = f.read(16)
        ciphertext = f.read()

    cipher_rsa = PKCS1_OAEP.new(private_key)
    aes_key = cipher_rsa.decrypt(enc_key)

    if aes_key != get_key(password):
        raise ValueError("❌ Wrong password")

    cipher = AES.new(aes_key, AES.MODE_EAX, nonce=nonce)
    data = cipher.decrypt_and_verify(ciphertext, tag)

    dec_file = file_path.replace(".enc", "_decrypted")
    with open(dec_file, "wb") as f:
        f.write(data)

    print("🔓 Decrypted:", dec_file)

# 🗄️ Store metadata
def store_metadata(file_name, current_hash, previous_hash, timestamp, user):
    query = """
    INSERT INTO evidence_records 
    (file_name, current_hash, previous_hash, timestamp, uploaded_by)
    VALUES (%s, %s, %s, %s, %s)
    """
    cursor.execute(query, (file_name, current_hash, previous_hash, timestamp, user))
    db.commit()

# 🚨 Cloud Integrity Check
def verify_cloud_integrity():
    print("\n🔍 Checking cloud integrity...")

    blob_service = BlobServiceClient.from_connection_string(connection_string)
    container_client = blob_service.get_container_client(container_name)

    cloud_files = set(blob.name for blob in container_client.list_blobs())

    cursor.execute("SELECT file_name, tamper_detected FROM evidence_records")
    records = cursor.fetchall()

    tamper_found = False

    for file_name, tamper_status in records:

        if file_name in cloud_files:
            print(f"✅ OK: {file_name}")

            if tamper_status == 1:
                cursor.execute(
                    "UPDATE evidence_records SET tamper_detected=0 WHERE file_name=%s",
                    (file_name,)
                )
                db.commit()

        else:
            print(f"🚨 MISSING: {file_name}")

            cursor.execute(
                "UPDATE evidence_records SET tamper_detected=1 WHERE file_name=%s",
                (file_name,)
            )
            db.commit()

            tamper_found = True

    if tamper_found:
        print("\n🚨 ALERT: Some files are missing or deleted!")
    else:
        print("\n✅ All files are intact")

# 🔗 Chain Integrity Check
def verify_chain():
    cursor.execute("SELECT id, file_name, current_hash, previous_hash FROM evidence_records ORDER BY id")
    rows = cursor.fetchall()

    prev_hash = "0"

    for row in rows:
        id, file_name, curr_hash, stored_prev = row

        if stored_prev != prev_hash:
            print(f"🚨 Chain tampering detected at: {file_name}")
            cursor.execute("UPDATE evidence_records SET tamper_detected=1 WHERE id=%s", (id,))
            db.commit()
            return

        prev_hash = curr_hash

    print("✅ Chain integrity verified")

# 📤 Upload pipeline
def upload_pipeline():
    root = Tk()
    root.withdraw()

    user = simpledialog.askstring("Login", "Enter username:")
    password = simpledialog.askstring("Password", "Enter encryption password:", show="*")

    file_path = filedialog.askopenfilename(title="Select Evidence File")

    if not file_path:
        print("❌ No file selected")
        return

    enc_file = encrypt_file(file_path, password)
    file_name = os.path.basename(enc_file)

    current_hash = generate_hash(enc_file)
    previous_hash = get_last_hash()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        blob_service = BlobServiceClient.from_connection_string(connection_string)
        blob_client = blob_service.get_blob_client(container=container_name, blob=file_name)

        with open(enc_file, "rb") as data:
            blob_client.upload_blob(data, overwrite=True)

        store_metadata(file_name, current_hash, previous_hash, timestamp, user)

        print("\n✅ Upload successful")
        print("📁 File:", file_name)
        print("🔍 Hash:", current_hash)
        print("⏱️ Timestamp:", timestamp)

    except Exception as e:
        print("❌ Error:", e)

# 📥 Retrieve pipeline
def decrypt_pipeline():
    root = Tk()
    root.withdraw()

    file_path = filedialog.askopenfilename(title="Select Encrypted File (.enc)")

    if not file_path:
        print("❌ No file selected")
        return

    password = simpledialog.askstring("Password", "Enter decryption password:", show="*")

    # 🔍 Checks
    verify_cloud_integrity()
    verify_chain()

    try:
        decrypt_file(file_path, password)
    except Exception as e:
        print("❌ Decryption error:", e)

# 🚀 MAIN
generate_keys()

print("\n1. Upload Secure Evidence")
print("2. Retrieve & Verify Evidence")

choice = input("Enter choice: ")

if choice == "1":
    upload_pipeline()
elif choice == "2":
    decrypt_pipeline()
else:
    print("❌ Invalid option")