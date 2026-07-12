import os
import cv2
import time
import serial
import hashlib

from datetime import datetime
from tkinter import Tk, filedialog, simpledialog

from azure.storage.blob import BlobServiceClient

from Crypto.Cipher import AES, PKCS1_OAEP
from Crypto.PublicKey import RSA
from Crypto.Protocol.KDF import PBKDF2

import mysql.connector

# ==================================================
# AZURE CONFIG
# ==================================================

connection_string = os.getenv("AZURE_CONNECTION_STRING", "")
container_name = os.getenv("AZURE_CONTAINER_NAME", "evidence")

# ==================================================
# MYSQL CONFIG
# ==================================================

def get_db():
    """Returns a fresh (connection, cursor) pair. Caller must close them."""
    conn = mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "evidence_db")
    )
    cur = conn.cursor()
    return conn, cur

# ==================================================
# ESP32 SERIAL PORT
# ==================================================

ESP32_PORT = "COM5"
BAUD_RATE = 115200
DETECTION_THRESHOLD = 30  # cm — objects closer than this trigger recording

# ==================================================
# KEY FUNCTIONS
# ==================================================

def get_key(password):
    return PBKDF2(password, b'salt123', dkLen=32)

# ==================================================
# RSA KEY GENERATION
# ==================================================

def generate_keys():

    if not os.path.exists("private.pem"):

        key = RSA.generate(2048)

        with open("private.pem", "wb") as f:
            f.write(key.export_key())

        with open("public.pem", "wb") as f:
            f.write(key.publickey().export_key())

# ==================================================
# HASHING
# ==================================================

def generate_hash(file_path):

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as f:

        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)

    return sha256.hexdigest()

# ==================================================
# BLOCKCHAIN CHAIN
# ==================================================

def get_last_hash():
    conn, cursor = get_db()
    try:
        cursor.execute(
            "SELECT current_hash FROM evidence_records ORDER BY id DESC LIMIT 1"
        )
        result = cursor.fetchone()
        return result[0] if result else "0"
    finally:
        cursor.close()
        conn.close()

def upgrade_database():
    try:
        conn, cursor = get_db()
        cursor.execute('''CREATE TABLE IF NOT EXISTS evidence_records (
            id INT AUTO_INCREMENT PRIMARY KEY,
            file_name VARCHAR(255),
            current_hash VARCHAR(255),
            previous_hash VARCHAR(255),
            timestamp VARCHAR(255),
            uploaded_by VARCHAR(255),
            case_folder VARCHAR(255) DEFAULT 'Uncategorized'
        )''')
        conn.commit()
    except Exception as e:
        print(f"Warning: Could not connect to database on startup: {e}")
        return
    try:
        cursor.execute("SELECT case_folder FROM evidence_records LIMIT 1")
        cursor.fetchall()
    except:
        try:
            cursor.execute("ALTER TABLE evidence_records ADD COLUMN case_folder VARCHAR(255) DEFAULT 'Uncategorized'")
            conn.commit()
        except:
            pass
    finally:
        cursor.close()
        conn.close()

upgrade_database()

# ==================================================
# ENCRYPTION
# ==================================================

def encrypt_file(file_path, password):

    with open("public.pem", "rb") as f:
        public_key = RSA.import_key(f.read())

    aes_key = get_key(password)

    cipher = AES.new(aes_key, AES.MODE_EAX)

    with open(file_path, "rb") as f:
        data = f.read()

    ciphertext, tag = cipher.encrypt_and_digest(data)

    cipher_rsa = PKCS1_OAEP.new(public_key)

    encrypted_aes_key = cipher_rsa.encrypt(aes_key)

    enc_file = file_path + ".enc"

    with open(enc_file, "wb") as f:

        f.write(len(encrypted_aes_key).to_bytes(2, 'big'))
        f.write(encrypted_aes_key)

        f.write(cipher.nonce)
        f.write(tag)

        f.write(ciphertext)

    return enc_file

# ==================================================
# DECRYPTION
# ==================================================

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
        raise ValueError("Wrong Password")

    cipher = AES.new(aes_key, AES.MODE_EAX, nonce=nonce)

    data = cipher.decrypt_and_verify(ciphertext, tag)

    output_file = file_path.replace(".enc", "_decrypted")

    with open(output_file, "wb") as f:
        f.write(data)

    print("Decrypted:", output_file)

# ==================================================
# MYSQL STORE
# ==================================================

def store_metadata(file_name,
                   current_hash,
                   previous_hash,
                   timestamp,
                   user,
                   case_folder="Uncategorized"):

    conn, cursor = get_db()
    try:
        query = """
        INSERT INTO evidence_records
        (
            file_name,
            current_hash,
            previous_hash,
            timestamp,
            uploaded_by,
            case_folder
        )
        VALUES (%s,%s,%s,%s,%s,%s)
        """

        cursor.execute(
            query,
            (
                file_name,
                current_hash,
                previous_hash,
                timestamp,
                user,
                case_folder
            )
        )

        conn.commit()
    finally:
        cursor.close()
        conn.close()

# ==================================================
# AZURE UPLOAD
# ==================================================

def upload_to_cloud(enc_file,
                    current_hash,
                    previous_hash,
                    timestamp,
                    user,
                    case_folder="Uncategorized"):

    try:

        blob_service = BlobServiceClient.from_connection_string(
            connection_string, connection_timeout=30
        )

        try:
            container_client = blob_service.get_container_client(container_name)
            container_client.create_container()
        except:
            pass

        blob_name = f"{case_folder}/{os.path.basename(enc_file)}"

        blob_client = blob_service.get_blob_client(
            container=container_name,
            blob=blob_name
        )

        with open(enc_file, "rb") as data:
            blob_client.upload_blob(
                data,
                overwrite=True
            )

        store_metadata(
            os.path.basename(enc_file),
            current_hash,
            previous_hash,
            timestamp,
            user,
            case_folder
        )

        print("Azure Upload Successful")

    except Exception as e:
        print("Azure Upload Failed:", e)
        raise RuntimeError(f"Cloud Error: {e}")

# ==================================================
# SENSOR VIDEO RECORDING
# ==================================================

current_frame = None
keep_running_sensor = False

def sensor_recording_pipeline(user=None, password=None, case_folder="Uncategorized"):
    global current_frame, keep_running_sensor
    keep_running_sensor = True

    if user is None:
        user = input("Enter Username: ")
    if password is None:
        password = input("Enter Encryption Password: ")

    try:
        ser = serial.Serial(
            ESP32_PORT,
            BAUD_RATE,
            timeout=0.1
        )
    except Exception as e:
        keep_running_sensor = False
        raise RuntimeError(f"ESP32 Connection Failed. Check COM port. Details: {e}")

    print("Waiting for sensor detection...")

    recording = False
    recording_start_time = 0
    
    # Pre-warm webcam for zero-lag streaming
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Minimize buffer to prevent lag
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    out = None
    filename = ""
    encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 70]  # Lower quality = faster streaming

    while keep_running_sensor:

        if ser.in_waiting:
            try:
                data = ser.readline().decode().strip()
                print("Sensor:", data)
            except UnicodeDecodeError:
                continue

            # ---- Determine if object is detected or gone ----
            stripped = data.strip()
            is_object = False
            is_no_object = False

            if stripped == "NO_OBJECT":
                is_no_object = True
            elif stripped == "OBJECT" or stripped == "DETECTED":
                is_object = True
            elif stripped.startswith("Distance:"):
                try:
                    dist = float(stripped.split(":")[1].strip())
                    if dist < DETECTION_THRESHOLD:
                        is_object = True
                    else:
                        is_no_object = True
                except (ValueError, IndexError):
                    pass

            # ---- STOP RECORDING ----
            if is_no_object and recording:
                elapsed = time.time() - recording_start_time
                if elapsed < 3:
                    continue  # Ignore brief blips, keep recording

                recording = False
                out.release()
                out = None

                print(f"Recording Stopped (duration: {elapsed:.1f}s)")
                time.sleep(2)

                if not os.path.exists(filename):
                    print("Video file not found")
                    continue
                if os.path.getsize(filename) == 0:
                    print("Recorded video is empty")
                    continue

                try:
                    enc_file = encrypt_file(filename, password)
                    current_hash = generate_hash(enc_file)
                    previous_hash = get_last_hash()
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    upload_to_cloud(
                        enc_file, current_hash, previous_hash,
                        timestamp, user, case_folder
                    )
                    print("Evidence Saved Securely to Azure Cloud")
                    os.remove(filename)
                    print("Original Video Deleted")
                except Exception as e:
                    print("Processing Error in Sensor Pipeline:", e)

            # ---- START RECORDING ----
            elif is_object and not recording:

                timestamp_name = datetime.now().strftime(
                    "%Y%m%d_%H%M%S"
                )

                filename = f"evidence_{timestamp_name}.avi"

                fourcc = cv2.VideoWriter_fourcc(*'XVID')

                out = cv2.VideoWriter(
                    filename,
                    fourcc,
                    20.0,
                    (640,480)
                )

                recording = True
                recording_start_time = time.time()

                print(f">>> RECORDING STARTED (Trigger: {data})")

        # Constantly read camera to prevent lag
        if cap is not None and cap.isOpened():
            ret, frame = cap.read()
            if ret:
                # Encode frame to JPEG for web streaming (lower quality = faster)
                ret_enc, buffer = cv2.imencode('.jpg', frame, encode_param)
                if ret_enc:
                    current_frame = buffer.tobytes()
                    
                # Write to file if recording
                if recording and out is not None:
                    out.write(frame)
        else:
            time.sleep(0.01)  # Small sleep when camera isn't ready

    # Clean up when stopped
    if cap is not None:
        cap.release()
    if out is not None:
        out.release()
    current_frame = None

    ser.close()

# ==================================================
# MANUAL FILE UPLOAD
# ==================================================

def manual_upload():

    root = Tk()
    root.withdraw()

    user = simpledialog.askstring(
        "User",
        "Enter Username:"
    )

    password = simpledialog.askstring(
        "Password",
        "Enter Encryption Password:",
        show="*"
    )

    file_path = filedialog.askopenfilename()

    if not file_path:
        return

    enc_file = encrypt_file(
        file_path,
        password
    )

    current_hash = generate_hash(enc_file)

    previous_hash = get_last_hash()

    timestamp = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    upload_to_cloud(
        enc_file,
        current_hash,
        previous_hash,
        timestamp,
        user
    )

def get_all_records():
    conn, cursor = get_db()
    try:
        cursor.execute("SELECT id, file_name, current_hash, previous_hash, timestamp, uploaded_by, case_folder FROM evidence_records ORDER BY id DESC")
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

# ==================================================
# MAIN
# ==================================================

if __name__ == "__main__":
    generate_keys()

    print("\n===== Secure Evidence System =====")
    print("1. Manual File Upload")
    print("2. ESP32 Sensor Video Recording")
    print("3. Decrypt Evidence")

    choice = input("Enter Choice: ")

    if choice == "1":
        manual_upload()

    elif choice == "2":
        sensor_recording_pipeline()

    elif choice == "3":
        root = Tk()
        root.withdraw()

        file_path = filedialog.askopenfilename(
            title="Select Encrypted File"
        )

        password = simpledialog.askstring(
            "Password",
            "Enter Password",
            show="*"
        )

        decrypt_file(
            file_path,
            password
        )

    else:
        print("Invalid Choice")