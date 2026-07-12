from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
from Crypto.Protocol.KDF import PBKDF2
import hashlib
import base64
import os


class EncryptionService:
    """Service for AES-256 encryption and decryption"""
    
    ALGORITHM = 'AES'
    KEY_SIZE = 32  # 256 bits
    BLOCK_SIZE = 16  # 128 bits (AES block size)
    ITERATIONS = 100000  # PBKDF2 iterations
    
    @staticmethod
    def generate_key():
        """Generate a random encryption key"""
        return get_random_bytes(EncryptionService.KEY_SIZE)
    
    @staticmethod
    def derive_key(password, salt=None):
        """Derive encryption key from password using PBKDF2"""
        if salt is None:
            salt = get_random_bytes(16)
        
        key = PBKDF2(
            password,
            salt,
            dkLen=EncryptionService.KEY_SIZE,
            count=EncryptionService.ITERATIONS
        )
        
        return key, salt
    
    @staticmethod
    def encrypt(data, key):
        """
        Encrypt data using AES-256-GCM
        
        Args:
            data: bytes to encrypt
            key: encryption key (32 bytes for AES-256)
        
        Returns:
            tuple: (iv, ciphertext, tag) all as bytes
        """
        if isinstance(data, str):
            data = data.encode('utf-8')
        
        # Generate random IV
        iv = get_random_bytes(AES.block_size)
        
        # Create cipher in GCM mode
        cipher = AES.new(key, AES.MODE_GCM, nonce=iv)
        
        # Encrypt and get authentication tag
        ciphertext, tag = cipher.encrypt_and_digest(data)
        
        return iv, ciphertext, tag
    
    @staticmethod
    def decrypt(iv, ciphertext, tag, key):
        """
        Decrypt data using AES-256-GCM
        
        Args:
            iv: initialization vector (bytes)
            ciphertext: encrypted data (bytes)
            tag: authentication tag (bytes)
            key: encryption key (32 bytes for AES-256)
        
        Returns:
            bytes: decrypted data
        """
        cipher = AES.new(key, AES.MODE_GCM, nonce=iv)
        plaintext = cipher.decrypt_and_verify(ciphertext, tag)
        return plaintext
    
    @staticmethod
    def encrypt_to_base64(data, key):
        """Encrypt data and return as base64 string with IV and tag"""
        iv, ciphertext, tag = EncryptionService.encrypt(data, key)
        
        # Combine: IV + tag + ciphertext (all base64 encoded)
        combined = iv + tag + ciphertext
        return base64.b64encode(combined).decode('utf-8')
    
    @staticmethod
    def decrypt_from_base64(encrypted_data, key):
        """Decrypt base64 encoded data"""
        combined = base64.b64decode(encrypted_data.encode('utf-8'))
        
        # Extract: IV (16 bytes) + tag (16 bytes) + ciphertext (rest)
        iv = combined[:16]
        tag = combined[16:32]
        ciphertext = combined[32:]
        
        return EncryptionService.decrypt(iv, ciphertext, tag, key)


class HashingService:
    """Service for SHA-256 hashing"""
    
    @staticmethod
    def generate_hash(data):
        """
        Generate SHA-256 hash of data
        
        Args:
            data: bytes or string to hash
        
        Returns:
            str: hexadecimal hash string
        """
        if isinstance(data, str):
            data = data.encode('utf-8')
        
        return hashlib.sha256(data).hexdigest()
    
    @staticmethod
    def generate_file_hash(file_path):
        """
        Generate SHA-256 hash of a file
        
        Args:
            file_path: path to file
        
        Returns:
            str: hexadecimal hash string
        """
        sha256_hash = hashlib.sha256()
        
        with open(file_path, 'rb') as f:
            for byte_block in iter(lambda: f.read(4096), b''):
                sha256_hash.update(byte_block)
        
        return sha256_hash.hexdigest()
    
    @staticmethod
    def generate_file_hash_stream(file_stream):
        """
        Generate SHA-256 hash from file stream
        
        Args:
            file_stream: file-like object
        
        Returns:
            str: hexadecimal hash string
        """
        sha256_hash = hashlib.sha256()
        
        while True:
            chunk = file_stream.read(4096)
            if not chunk:
                break
            sha256_hash.update(chunk)
        
        return sha256_hash.hexdigest()
    
    @staticmethod
    def verify_hash(data, expected_hash):
        """
        Verify if data matches expected hash
        
        Args:
            data: bytes or string to verify
            expected_hash: expected SHA-256 hash string
        
        Returns:
            bool: True if hash matches
        """
        actual_hash = HashingService.generate_hash(data)
        return actual_hash == expected_hash
    
    @staticmethod
    def verify_file_hash(file_path, expected_hash):
        """
        Verify if file matches expected hash
        
        Args:
            file_path: path to file
            expected_hash: expected SHA-256 hash string
        
        Returns:
            bool: True if hash matches
        """
        actual_hash = HashingService.generate_file_hash(file_path)
        return actual_hash == expected_hash
