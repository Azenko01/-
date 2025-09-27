"""
Модуль генерації маскуючого шуму
Noise Generation Module for Audio Protection
"""

import numpy as np
import sounddevice as sd
import threading
import time
from typing import Optional, Callable
from enum import Enum

class NoiseType(Enum):
    """Типи шуму для маскування"""
    WHITE = "white"      # Білий шум - рівномірний спектр
    PINK = "pink"        # Рожевий шум - спадаючий спектр 1/f
    BROWN = "brown"      # Коричневий шум - спадаючий спектр 1/f²
    BLUE = "blue"        # Блакитний шум - зростаючий спектр
    VIOLET = "violet"    # Фіолетовий шум - різко зростаючий спектр

class NoiseGenerator:
    """Генератор маскуючого шуму для захисту від підслуховування"""
    
    def __init__(self, sample_rate: int = 44100, buffer_size: int = 1024):
        self.sample_rate = sample_rate
        self.buffer_size = buffer_size
        self.is_playing = False
        self.current_noise_type = NoiseType.WHITE
        self.volume = 0.3
        self.fade_duration = 2.0  # Секунди для плавного включення/виключення
        
        # Для генерації рожевого та коричневого шуму
        self._pink_state = np.zeros(7)
        self._brown_state = 0.0
        
        # Потік відтворення
        self._playback_thread = None
        self._stop_event = threading.Event()
        
        print("🔊 Генератор маскуючого шуму ініціалізовано")
    
    def generate_white_noise(self, duration: float) -> np.ndarray:
        """Генерація білого шуму"""
        samples = int(duration * self.sample_rate)
        return np.random.normal(0, 1, samples).astype(np.float32)
    
    def generate_pink_noise(self, duration: float) -> np.ndarray:
        """Генерація рожевого шуму (1/f спектр)"""
        samples = int(duration * self.sample_rate)
        output = np.zeros(samples, dtype=np.float32)
        
        # Алгоритм Voss-McCartney для рожевого шуму
        for i in range(samples):
            white = np.random.normal(0, 1)
            
            # Оновлення стану фільтрів
            self._pink_state[0] = 0.99886 * self._pink_state[0] + white * 0.0555179
            self._pink_state[1] = 0.99332 * self._pink_state[1] + white * 0.0750759
            self._pink_state[2] = 0.96900 * self._pink_state[2] + white * 0.1538520
            self._pink_state[3] = 0.86650 * self._pink_state[3] + white * 0.3104856
            self._pink_state[4] = 0.55000 * self._pink_state[4] + white * 0.5329522
            self._pink_state[5] = -0.7616 * self._pink_state[5] - white * 0.0168980
            
            output[i] = (self._pink_state[0] + self._pink_state[1] + 
                        self._pink_state[2] + self._pink_state[3] + 
                        self._pink_state[4] + self._pink_state[5] + 
                        self._pink_state[6] + white * 0.5362) * 0.11
            
            self._pink_state[6] = white * 0.115926
        
        return output
    
    def generate_brown_noise(self, duration: float) -> np.ndarray:
        """Генерація коричневого шуму (1/f² спектр)"""
        samples = int(duration * self.sample_rate)
        output = np.zeros(samples, dtype=np.float32)
        
        # Інтегрування білого шуму для отримання коричневого
        for i in range(samples):
            white = np.random.normal(0, 1)
            self._brown_state += (white - self._brown_state) * 0.02
            output[i] = self._brown_state * 3.5  # Масштабування
        
        return output
    
    def generate_blue_noise(self, duration: float) -> np.ndarray:
        """Генерація блакитного шуму (f спектр)"""
        samples = int(duration * self.sample_rate)
        white = np.random.normal(0, 1, samples)
        
        # Диференціювання білого шуму
        blue = np.diff(white, prepend=white[0])
        return blue.astype(np.float32)
    
    def generate_violet_noise(self, duration: float) -> np.ndarray:
        """Генерація фіолетового шуму (f² спектр)"""
        samples = int(duration * self.sample_rate)
        white = np.random.normal(0, 1, samples)
        
        # Подвійне диференціювання
        violet = np.diff(np.diff(white, prepend=white[0]), prepend=white[0])
        return violet.astype(np.float32)
    
    def generate_noise(self, noise_type: NoiseType, duration: float) -> np.ndarray:
        """Генерація шуму заданого типу"""
        generators = {
            NoiseType.WHITE: self.generate_white_noise,
            NoiseType.PINK: self.generate_pink_noise,
            NoiseType.BROWN: self.generate_brown_noise,
            NoiseType.BLUE: self.generate_blue_noise,
            NoiseType.VIOLET: self.generate_violet_noise
        }
        
        noise = generators[noise_type](duration)
        
        # Нормалізація та застосування гучності
        noise = noise / np.max(np.abs(noise)) * self.volume
        
        return noise
    
    def apply_fade(self, audio: np.ndarray, fade_in: bool = True, fade_out: bool = True) -> np.ndarray:
        """Застосування плавного включення/виключення"""
        fade_samples = int(self.fade_duration * self.sample_rate)
        fade_samples = min(fade_samples, len(audio) // 2)
        
        if fade_in and fade_samples > 0:
            fade_curve = np.linspace(0, 1, fade_samples)
            audio[:fade_samples] *= fade_curve
        
        if fade_out and fade_samples > 0:
            fade_curve = np.linspace(1, 0, fade_samples)
            audio[-fade_samples:] *= fade_curve
        
        return audio
    
    def _playback_loop(self):
        """Основний цикл відтворення шуму"""
        print(f"🎵 Початок відтворення {self.current_noise_type.value} шуму")
        
        try:
            with sd.OutputStream(
                samplerate=self.sample_rate,
                channels=1,
                callback=self._audio_callback,
                blocksize=self.buffer_size
            ):
                while not self._stop_event.is_set():
                    time.sleep(0.1)
        except Exception as e:
            print(f"❌ Помилка відтворення: {e}")
        
        print("🔇 Відтворення шуму зупинено")
    
    def _audio_callback(self, outdata, frames, time, status):
        """Callback для генерації аудіо в реальному часі"""
        if status:
            print(f"⚠️ Статус аудіо: {status}")
        
        # Генерація шуму для поточного буфера
        duration = frames / self.sample_rate
        noise = self.generate_noise(self.current_noise_type, duration)
        
        # Заповнення вихідного буфера
        outdata[:len(noise), 0] = noise
        if len(noise) < frames:
            outdata[len(noise):, 0] = 0
    
    def start_noise(self, noise_type: NoiseType = NoiseType.WHITE):
        """Запуск генерації шуму"""
        if self.is_playing:
            print("⚠️ Шум вже відтворюється!")
            return
        
        self.current_noise_type = noise_type
        self.is_playing = True
        self._stop_event.clear()
        
        # Запуск потоку відтворення
        self._playback_thread = threading.Thread(target=self._playback_loop, daemon=True)
        self._playback_thread.start()
        
        print(f"▶️ Запущено {noise_type.value} шум (гучність: {self.volume:.1%})")
    
    def stop_noise(self):
        """Зупинка генерації шуму"""
        if not self.is_playing:
            print("⚠️ Шум не відтворюється!")
            return
        
        print("⏹️ Зупинка шуму...")
        self._stop_event.set()
        
        if self._playback_thread and self._playback_thread.is_alive():
            self._playback_thread.join(timeout=3.0)
        
        self.is_playing = False
        print("✅ Шум зупинено")
    
    def change_noise_type(self, noise_type: NoiseType):
        """Зміна типу шуму під час відтворення"""
        self.current_noise_type = noise_type
        print(f"🔄 Змінено тип шуму на: {noise_type.value}")
    
    def set_volume(self, volume: float):
        """Встановлення гучності (0.0 - 1.0)"""
        self.volume = max(0.0, min(1.0, volume))
        print(f"🔊 Гучність встановлено: {self.volume:.1%}")
    
    def get_status(self) -> dict:
        """Отримання статусу генератора"""
        return {
            'is_playing': self.is_playing,
            'noise_type': self.current_noise_type.value,
            'volume': self.volume,
            'sample_rate': self.sample_rate,
            'buffer_size': self.buffer_size
        }

# Приклад використання
if __name__ == "__main__":
    # Створення генератора
    generator = NoiseGenerator()
    
    try:
        print("🧪 Тестування генератора шуму...")
        
        # Тест різних типів шуму
        noise_types = [NoiseType.WHITE, NoiseType.PINK, NoiseType.BROWN]
        
        for noise_type in noise_types:
            print(f"\n🔊 Тестування {noise_type.value} шуму...")
            generator.start_noise(noise_type)
            time.sleep(3)
            generator.stop_noise()
            time.sleep(1)
        
        print("\n✅ Тестування завершено!")
        
    except KeyboardInterrupt:
        print("\n🔴 Переривання користувачем...")
    finally:
        generator.stop_noise()
