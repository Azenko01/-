"""
Модуль шифрування аудіо-потоків для захищеної передачі
Audio Encryption Module for Secure Audio Transmission
"""

import numpy as np
import sounddevice as sd
import wave
import io
import os
import threading
import time
from typing import Optional, Tuple, Union, Dict, Any
from dataclasses import dataclass
from enum import Enum

# Криптографічні бібліотеки
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
import secrets
import base64

class EncryptionMethod(Enum):
    """Методи шифрування"""
    AES_256_GCM = "aes_256_gcm"      # AES-256 в режимі GCM
    AES_256_CBC = "aes_256_cbc"      # AES-256 в режимі CBC
    RSA_2048 = "rsa_2048"            # RSA-2048
    RSA_4096 = "rsa_4096"            # RSA-4096
    HYBRID = "hybrid"                # Гібридне шифрування (RSA + AES)

@dataclass
class EncryptionConfig:
    """Конфігурація шифрування"""
    method: EncryptionMethod = EncryptionMethod.AES_256_GCM
    key_derivation_iterations: int = 100000
    salt_length: int = 32
    iv_length: int = 16
    chunk_size: int = 4096
    compression_enabled: bool = True

class AudioEncryptor:
    """Система шифрування аудіо для захищеної передачі"""
    
    def __init__(self, config: Optional[EncryptionConfig] = None):
        self.config = config or EncryptionConfig()
        
        # Ключі шифрування
        self.symmetric_key = None
        self.private_key = None
        self.public_key = None
        
        # Стан шифрування
        self.is_initialized = False
        self.encryption_stats = {
            'bytes_encrypted': 0,
            'bytes_decrypted': 0,
            'operations_count': 0,
            'errors_count': 0
        }
        
        print("🔐 Модуль шифрування аудіо ініціалізовано")
        print(f"🔒 Метод: {self.config.method.value}")
    
    def generate_symmetric_key(self, password: Optional[str] = None) -> bytes:
        """Генерація симетричного ключа"""
        if password:
            # Генерація ключа з пароля
            salt = secrets.token_bytes(self.config.salt_length)
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,  # 256 біт
                salt=salt,
                iterations=self.config.key_derivation_iterations,
                backend=default_backend()
            )
            key = kdf.derive(password.encode())
            
            # Збереження солі для подальшого використання
            self._salt = salt
            
        else:
            # Генерація випадкового ключа
            key = secrets.token_bytes(32)  # 256 біт
            self._salt = None
        
        self.symmetric_key = key
        print("🔑 Симетричний ключ згенеровано")
        return key
    
    def generate_rsa_keypair(self, key_size: int = 2048) -> Tuple[bytes, bytes]:
        """Генерація пари ключів RSA"""
        # Генерація приватного ключа
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=key_size,
            backend=default_backend()
        )
        
        # Отримання публічного ключа
        public_key = private_key.public_key()
        
        # Серіалізація ключів
        private_pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )
        
        public_pem = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        
        self.private_key = private_key
        self.public_key = public_key
        
        print(f"🔐 RSA ключі згенеровано ({key_size} біт)")
        return private_pem, public_pem
    
    def load_rsa_keys(self, private_key_pem: bytes, public_key_pem: Optional[bytes] = None):
        """Завантаження RSA ключів"""
        # Завантаження приватного ключа
        self.private_key = serialization.load_pem_private_key(
            private_key_pem,
            password=None,
            backend=default_backend()
        )
        
        # Завантаження публічного ключа (якщо надано)
        if public_key_pem:
            self.public_key = serialization.load_pem_public_key(
                public_key_pem,
                backend=default_backend()
            )
        else:
            # Отримання публічного ключа з приватного
            self.public_key = self.private_key.public_key()
        
        print("🔑 RSA ключі завантажено")
    
    def initialize_encryption(self, password: Optional[str] = None, 
                            rsa_key_size: int = 2048) -> Dict[str, Any]:
        """Ініціалізація системи шифрування"""
        result = {}
        
        if self.config.method in [EncryptionMethod.AES_256_GCM, EncryptionMethod.AES_256_CBC]:
            # Генерація симетричного ключа
            key = self.generate_symmetric_key(password)
            result['symmetric_key'] = base64.b64encode(key).decode()
            if hasattr(self, '_salt') and self._salt:
                result['salt'] = base64.b64encode(self._salt).decode()
        
        elif self.config.method in [EncryptionMethod.RSA_2048, EncryptionMethod.RSA_4096]:
            # Генерація RSA ключів
            key_size = 4096 if self.config.method == EncryptionMethod.RSA_4096 else 2048
            private_pem, public_pem = self.generate_rsa_keypair(key_size)
            result['private_key'] = base64.b64encode(private_pem).decode()
            result['public_key'] = base64.b64encode(public_pem).decode()
        
        elif self.config.method == EncryptionMethod.HYBRID:
            # Гібридне шифрування
            symmetric_key = self.generate_symmetric_key()
            private_pem, public_pem = self.generate_rsa_keypair(rsa_key_size)
            
            result['symmetric_key'] = base64.b64encode(symmetric_key).decode()
            result['private_key'] = base64.b64encode(private_pem).decode()
            result['public_key'] = base64.b64encode(public_pem).decode()
        
        self.is_initialized = True
        print("✅ Система шифрування ініціалізована")
        return result
    
    def encrypt_audio_data(self, audio_data: np.ndarray) -> bytes:
        """Шифрування аудіо даних"""
        if not self.is_initialized:
            raise ValueError("Система шифрування не ініціалізована!")
        
        # Конвертація аудіо в байти
        audio_bytes = self._audio_to_bytes(audio_data)
        
        # Стиснення (якщо увімкнено)
        if self.config.compression_enabled:
            audio_bytes = self._compress_audio(audio_bytes)
        
        # Шифрування
        if self.config.method == EncryptionMethod.AES_256_GCM:
            encrypted_data = self._encrypt_aes_gcm(audio_bytes)
        elif self.config.method == EncryptionMethod.AES_256_CBC:
            encrypted_data = self._encrypt_aes_cbc(audio_bytes)
        elif self.config.method in [EncryptionMethod.RSA_2048, EncryptionMethod.RSA_4096]:
            encrypted_data = self._encrypt_rsa(audio_bytes)
        elif self.config.method == EncryptionMethod.HYBRID:
            encrypted_data = self._encrypt_hybrid(audio_bytes)
        else:
            raise ValueError(f"Непідтримуваний метод шифрування: {self.config.method}")
        
        # Оновлення статистики
        self.encryption_stats['bytes_encrypted'] += len(audio_bytes)
        self.encryption_stats['operations_count'] += 1
        
        return encrypted_data
    
    def decrypt_audio_data(self, encrypted_data: bytes) -> np.ndarray:
        """Розшифрування аудіо даних"""
        if not self.is_initialized:
            raise ValueError("Система шифрування не ініціалізована!")
        
        try:
            # Розшифрування
            if self.config.method == EncryptionMethod.AES_256_GCM:
                audio_bytes = self._decrypt_aes_gcm(encrypted_data)
            elif self.config.method == EncryptionMethod.AES_256_CBC:
                audio_bytes = self._decrypt_aes_cbc(encrypted_data)
            elif self.config.method in [EncryptionMethod.RSA_2048, EncryptionMethod.RSA_4096]:
                audio_bytes = self._decrypt_rsa(encrypted_data)
            elif self.config.method == EncryptionMethod.HYBRID:
                audio_bytes = self._decrypt_hybrid(encrypted_data)
            else:
                raise ValueError(f"Непідтримуваний метод шифрування: {self.config.method}")
            
            # Розпакування (якщо було стиснення)
            if self.config.compression_enabled:
                audio_bytes = self._decompress_audio(audio_bytes)
            
            # Конвертація назад в аудіо
            audio_data = self._bytes_to_audio(audio_bytes)
            
            # Оновлення статистики
            self.encryption_stats['bytes_decrypted'] += len(audio_bytes)
            
            return audio_data
            
        except Exception as e:
            self.encryption_stats['errors_count'] += 1
            raise e
    
    def _encrypt_aes_gcm(self, data: bytes) -> bytes:
        """Шифрування AES-256-GCM"""
        # Генерація IV
        iv = secrets.token_bytes(12)  # 96 біт для GCM
        
        # Створення шифру
        cipher = Cipher(
            algorithms.AES(self.symmetric_key),
            modes.GCM(iv),
            backend=default_backend()
        )
        encryptor = cipher.encryptor()
        
        # Шифрування
        ciphertext = encryptor.update(data) + encryptor.finalize()
        
        # Повернення IV + tag + ciphertext
        return iv + encryptor.tag + ciphertext
    
    def _decrypt_aes_gcm(self, encrypted_data: bytes) -> bytes:
        """Розшифрування AES-256-GCM"""
        # Розбір даних
        iv = encrypted_data[:12]
        tag = encrypted_data[12:28]
        ciphertext = encrypted_data[28:]
        
        # Створення шифру
        cipher = Cipher(
            algorithms.AES(self.symmetric_key),
            modes.GCM(iv, tag),
            backend=default_backend()
        )
        decryptor = cipher.decryptor()
        
        # Розшифрування
        return decryptor.update(ciphertext) + decryptor.finalize()
    
    def _encrypt_aes_cbc(self, data: bytes) -> bytes:
        """Шифрування AES-256-CBC"""
        # Генерація IV
        iv = secrets.token_bytes(16)
        
        # Padding до кратності 16 байт
        padding_length = 16 - (len(data) % 16)
        padded_data = data + bytes([padding_length] * padding_length)
        
        # Створення шифру
        cipher = Cipher(
            algorithms.AES(self.symmetric_key),
            modes.CBC(iv),
            backend=default_backend()
        )
        encryptor = cipher.encryptor()
        
        # Шифрування
        ciphertext = encryptor.update(padded_data) + encryptor.finalize()
        
        return iv + ciphertext
    
    def _decrypt_aes_cbc(self, encrypted_data: bytes) -> bytes:
        """Розшифрування AES-256-CBC"""
        # Розбір даних
        iv = encrypted_data[:16]
        ciphertext = encrypted_data[16:]
        
        # Створення шифру
        cipher = Cipher(
            algorithms.AES(self.symmetric_key),
            modes.CBC(iv),
            backend=default_backend()
        )
        decryptor = cipher.decryptor()
        
        # Розшифрування
        padded_data = decryptor.update(ciphertext) + decryptor.finalize()
        
        # Видалення padding
        padding_length = padded_data[-1]
        return padded_data[:-padding_length]
    
    def _encrypt_rsa(self, data: bytes) -> bytes:
        """Шифрування RSA"""
        if not self.public_key:
            raise ValueError("Публічний ключ не завантажено!")
        
        # RSA може шифрувати обмежену кількість даних
        max_chunk_size = (self.public_key.key_size // 8) - 42  # OAEP padding
        
        encrypted_chunks = []
        for i in range(0, len(data), max_chunk_size):
            chunk = data[i:i + max_chunk_size]
            encrypted_chunk = self.public_key.encrypt(
                chunk,
                padding.OAEP(
                    mgf=padding.MGF1(algorithm=hashes.SHA256()),
                    algorithm=hashes.SHA256(),
                    label=None
                )
            )
            encrypted_chunks.append(encrypted_chunk)
        
        # Об'єднання зашифрованих частин
        return b''.join(encrypted_chunks)
    
    def _decrypt_rsa(self, encrypted_data: bytes) -> bytes:
        """Розшифрування RSA"""
        if not self.private_key:
            raise ValueError("Приватний ключ не завантажено!")
        
        chunk_size = self.private_key.key_size // 8
        
        decrypted_chunks = []
        for i in range(0, len(encrypted_data), chunk_size):
            chunk = encrypted_data[i:i + chunk_size]
            decrypted_chunk = self.private_key.decrypt(
                chunk,
                padding.OAEP(
                    mgf=padding.MGF1(algorithm=hashes.SHA256()),
                    algorithm=hashes.SHA256(),
                    label=None
                )
            )
            decrypted_chunks.append(decrypted_chunk)
        
        return b''.join(decrypted_chunks)
    
    def _encrypt_hybrid(self, data: bytes) -> bytes:
        """Гібридне шифрування (RSA + AES)"""
        # Генерація сесійного ключа AES
        session_key = secrets.token_bytes(32)
        
        # Шифрування даних AES
        temp_key = self.symmetric_key
        self.symmetric_key = session_key
        encrypted_data = self._encrypt_aes_gcm(data)
        self.symmetric_key = temp_key
        
        # Шифрування сесійного ключа RSA
        encrypted_session_key = self.public_key.encrypt(
            session_key,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )
        
        # Повернення: довжина ключа (4 байти) + зашифрований ключ + зашифровані дані
        key_length = len(encrypted_session_key).to_bytes(4, 'big')
        return key_length + encrypted_session_key + encrypted_data
    
    def _decrypt_hybrid(self, encrypted_data: bytes) -> bytes:
        """Розшифрування гібридного шифрування"""
        # Розбір даних
        key_length = int.from_bytes(encrypted_data[:4], 'big')
        encrypted_session_key = encrypted_data[4:4 + key_length]
        encrypted_content = encrypted_data[4 + key_length:]
        
        # Розшифрування сесійного ключа
        session_key = self.private_key.decrypt(
            encrypted_session_key,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )
        
        # Розшифрування даних
        temp_key = self.symmetric_key
        self.symmetric_key = session_key
        decrypted_data = self._decrypt_aes_gcm(encrypted_content)
        self.symmetric_key = temp_key
        
        return decrypted_data
    
    def _audio_to_bytes(self, audio_data: np.ndarray) -> bytes:
        """Конвертація аудіо в байти"""
        # Нормалізація до int16
        if audio_data.dtype != np.int16:
            audio_data = (audio_data * 32767).astype(np.int16)
        
        return audio_data.tobytes()
    
    def _bytes_to_audio(self, audio_bytes: bytes) -> np.ndarray:
        """Конвертація байтів в аудіо"""
        return np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32767.0
    
    def _compress_audio(self, audio_bytes: bytes) -> bytes:
        """Стиснення аудіо (заглушка - можна додати реальне стиснення)"""
        # Тут можна додати реальне стиснення (zlib, lzma тощо)
        import zlib
        return zlib.compress(audio_bytes)
    
    def _decompress_audio(self, compressed_bytes: bytes) -> bytes:
        """Розпакування аудіо"""
        import zlib
        return zlib.decompress(compressed_bytes)
    
    def encrypt_audio_file(self, input_file: str, output_file: str) -> bool:
        """Шифрування аудіо файлу"""
        try:
            # Читання аудіо файлу
            with wave.open(input_file, 'rb') as wav_file:
                frames = wav_file.readframes(wav_file.getnframes())
                params = wav_file.getparams()
            
            # Конвертація в numpy array
            audio_data = np.frombuffer(frames, dtype=np.int16)
            
            # Шифрування
            encrypted_data = self.encrypt_audio_data(audio_data)
            
            # Збереження зашифрованого файлу
            with open(output_file, 'wb') as f:
                # Збереження параметрів WAV файлу
                params_bytes = str(params).encode()
                params_length = len(params_bytes).to_bytes(4, 'big')
                f.write(params_length + params_bytes + encrypted_data)
            
            print(f"🔐 Файл зашифровано: {output_file}")
            return True
            
        except Exception as e:
            print(f"❌ Помилка шифрування файлу: {e}")
            return False
    
    def decrypt_audio_file(self, input_file: str, output_file: str) -> bool:
        """Розшифрування аудіо файлу"""
        try:
            # Читання зашифрованого файлу
            with open(input_file, 'rb') as f:
                params_length = int.from_bytes(f.read(4), 'big')
                params_bytes = f.read(params_length)
                encrypted_data = f.read()
            
            # Відновлення параметрів
            params = eval(params_bytes.decode())
            
            # Розшифрування
            audio_data = self.decrypt_audio_data(encrypted_data)
            
            # Збереження розшифрованого файлу
            with wave.open(output_file, 'wb') as wav_file:
                wav_file.setparams(params)
                wav_file.writeframes(audio_data.astype(np.int16).tobytes())
            
            print(f"🔓 Файл розшифровано: {output_file}")
            return True
            
        except Exception as e:
            print(f"❌ Помилка розшифрування файлу: {e}")
            return False
    
    def get_encryption_stats(self) -> Dict[str, Any]:
        """Отримання статистики шифрування"""
        return {
            'method': self.config.method.value,
            'is_initialized': self.is_initialized,
            'stats': self.encryption_stats.copy(),
            'has_symmetric_key': self.symmetric_key is not None,
            'has_rsa_keys': self.private_key is not None and self.public_key is not None
        }

# Приклад використання
if __name__ == "__main__":
    # Створення системи шифрування
    config = EncryptionConfig(method=EncryptionMethod.HYBRID)
    encryptor = AudioEncryptor(config)
    
    try:
        print("🧪 Тестування системи шифрування аудіо...")
        
        # Ініціалізація
        keys = encryptor.initialize_encryption(password="test_password_123")
        print("🔑 Ключі згенеровано")
        
        # Тестові аудіо дані
        sample_rate = 44100
        duration = 2.0
        frequency = 440.0  # Нота A4
        
        t = np.linspace(0, duration, int(sample_rate * duration), False)
        test_audio = np.sin(2 * np.pi * frequency * t).astype(np.float32)
        
        print(f"🎵 Створено тестовий сигнал: {len(test_audio)} семплів")
        
        # Шифрування
        start_time = time.time()
        encrypted_data = encryptor.encrypt_audio_data(test_audio)
        encrypt_time = time.time() - start_time
        
        print(f"🔐 Шифрування завершено за {encrypt_time:.3f} сек")
        print(f"📊 Розмір: {len(test_audio) * 4} → {len(encrypted_data)} байт")
        
        # Розшифрування
        start_time = time.time()
        decrypted_audio = encryptor.decrypt_audio_data(encrypted_data)
        decrypt_time = time.time() - start_time
        
        print(f"🔓 Розшифрування завершено за {decrypt_time:.3f} сек")
        
        # Перевірка цілісності
        mse = np.mean((test_audio - decrypted_audio) ** 2)
        print(f"🎯 Середньоквадратична помилка: {mse:.2e}")
        
        # Статистика
        stats = encryptor.get_encryption_stats()
        print(f"📈 Статистика: {stats}")
        
        print("✅ Тестування завершено успішно!")
        
    except Exception as e:
        print(f"❌ Помилка тестування: {e}")
