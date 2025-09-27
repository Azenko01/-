"""
Модуль генерації ультразвукових сигналів для блокування мікрофонів
Ultrasonic Signal Generator for Microphone Jamming
"""

import numpy as np
import sounddevice as sd
import threading
import time
from typing import Optional, List, Tuple
from enum import Enum
from dataclasses import dataclass

class UltrasonicPattern(Enum):
    """Патерни ультразвукових сигналів"""
    CONTINUOUS = "continuous"      # Безперервний сигнал
    PULSED = "pulsed"             # Імпульсний сигнал
    SWEPT = "swept"               # Сигнал зі змінною частотою
    RANDOM = "random"             # Випадковий патерн
    INTERFERENCE = "interference"  # Інтерференційний патерн

@dataclass
class UltrasonicConfig:
    """Конфігурація ультразвукового генератора"""
    base_frequency: float = 20000.0    # Базова частота (Гц)
    frequency_range: Tuple[float, float] = (18000.0, 22000.0)  # Діапазон частот
    amplitude: float = 0.8             # Амплітуда сигналу (0.0-1.0)
    pulse_duration: float = 0.1        # Тривалість імпульсу (сек)
    pulse_interval: float = 0.05       # Інтервал між імпульсами (сек)
    sweep_rate: float = 1000.0         # Швидкість розгортки частоти (Гц/сек)
    modulation_depth: float = 0.3      # Глибина модуляції

class UltrasonicGenerator:
    """Генератор ультразвукових сигналів для захисту від підслуховування"""
    
    def __init__(self, sample_rate: int = 96000, buffer_size: int = 1024):
        # Високий sample_rate для якісного відтворення ультразвуку
        self.sample_rate = sample_rate
        self.buffer_size = buffer_size
        self.config = UltrasonicConfig()
        
        self.is_active = False
        self.current_pattern = UltrasonicPattern.CONTINUOUS
        
        # Стан генератора
        self._phase = 0.0
        self._sweep_phase = 0.0
        self._pulse_timer = 0.0
        self._random_seed = np.random.RandomState(42)
        
        # Потік відтворення
        self._playback_thread = None
        self._stop_event = threading.Event()
        
        # Перевірка можливостей аудіосистеми
        self._check_audio_capabilities()
        
        print("📡 Ультразвуковий генератор ініціалізовано")
        print(f"🔊 Частота дискретизації: {self.sample_rate} Hz")
        print(f"📊 Діапазон частот: {self.config.frequency_range[0]}-{self.config.frequency_range[1]} Hz")
    
    def _check_audio_capabilities(self):
        """Перевірка можливостей аудіосистеми"""
        try:
            devices = sd.query_devices()
            output_device = sd.default.device[1]
            device_info = sd.query_devices(output_device)
            
            max_sample_rate = device_info['default_samplerate']
            if max_sample_rate < self.sample_rate:
                print(f"⚠️ Пристрій підтримує максимум {max_sample_rate} Hz")
                print(f"🔧 Рекомендується використовувати {int(max_sample_rate)} Hz")
            
            print(f"🎧 Вихідний пристрій: {device_info['name']}")
            print(f"📈 Максимальна частота: {max_sample_rate} Hz")
            
        except Exception as e:
            print(f"⚠️ Не вдалося перевірити аудіопристрої: {e}")
    
    def generate_continuous_signal(self, duration: float, frequency: float) -> np.ndarray:
        """Генерація безперервного ультразвукового сигналу"""
        samples = int(duration * self.sample_rate)
        t = np.linspace(0, duration, samples, False)
        
        # Основний синусоїдальний сигнал
        signal = np.sin(2 * np.pi * frequency * t + self._phase)
        
        # Оновлення фази для безперервності
        self._phase = (self._phase + 2 * np.pi * frequency * duration) % (2 * np.pi)
        
        return signal * self.config.amplitude
    
    def generate_pulsed_signal(self, duration: float, frequency: float) -> np.ndarray:
        """Генерація імпульсного ультразвукового сигналу"""
        samples = int(duration * self.sample_rate)
        signal = np.zeros(samples)
        
        pulse_samples = int(self.config.pulse_duration * self.sample_rate)
        interval_samples = int(self.config.pulse_interval * self.sample_rate)
        cycle_samples = pulse_samples + interval_samples
        
        for i in range(0, samples, cycle_samples):
            end_idx = min(i + pulse_samples, samples)
            pulse_duration = (end_idx - i) / self.sample_rate
            
            if pulse_duration > 0:
                pulse = self.generate_continuous_signal(pulse_duration, frequency)
                signal[i:end_idx] = pulse[:end_idx-i]
        
        return signal
    
    def generate_swept_signal(self, duration: float) -> np.ndarray:
        """Генерація сигналу зі змінною частотою (sweep)"""
        samples = int(duration * self.sample_rate)
        t = np.linspace(0, duration, samples, False)
        
        # Лінійна розгортка частоти
        f_start, f_end = self.config.frequency_range
        frequency = f_start + (f_end - f_start) * (t / duration)
        
        # Генерація сигналу з змінною частотою
        phase = 2 * np.pi * np.cumsum(frequency) / self.sample_rate + self._sweep_phase
        signal = np.sin(phase)
        
        # Оновлення фази
        self._sweep_phase = phase[-1] % (2 * np.pi)
        
        return signal * self.config.amplitude
    
    def generate_random_signal(self, duration: float) -> np.ndarray:
        """Генерація випадкового ультразвукового патерну"""
        samples = int(duration * self.sample_rate)
        signal = np.zeros(samples)
        
        # Випадкові частоти в ультразвуковому діапазоні
        num_segments = max(1, int(duration * 10))  # 10 сегментів на секунду
        segment_size = samples // num_segments
        
        for i in range(num_segments):
            start_idx = i * segment_size
            end_idx = min((i + 1) * segment_size, samples)
            
            # Випадкова частота
            freq = self._random_seed.uniform(*self.config.frequency_range)
            
            # Випадкова амплітуда
            amp = self._random_seed.uniform(0.3, 1.0) * self.config.amplitude
            
            # Генерація сегменту
            segment_duration = (end_idx - start_idx) / self.sample_rate
            segment = self.generate_continuous_signal(segment_duration, freq) * amp
            signal[start_idx:end_idx] = segment[:end_idx-start_idx]
        
        return signal
    
    def generate_interference_signal(self, duration: float) -> np.ndarray:
        """Генерація інтерференційного сигналу (кілька частот одночасно)"""
        samples = int(duration * self.sample_rate)
        signal = np.zeros(samples)
        
        # Кілька частот для створення інтерференції
        frequencies = [
            self.config.base_frequency,
            self.config.base_frequency * 1.1,
            self.config.base_frequency * 0.9,
            (self.config.frequency_range[0] + self.config.frequency_range[1]) / 2
        ]
        
        for freq in frequencies:
            component = self.generate_continuous_signal(duration, freq)
            signal += component * (0.25 * self.config.amplitude)  # Розподіл амплітуди
        
        # Нормалізація
        max_val = np.max(np.abs(signal))
        if max_val > 0:
            signal = signal / max_val * self.config.amplitude
        
        return signal
    
    def generate_ultrasonic_signal(self, duration: float) -> np.ndarray:
        """Генерація ультразвукового сигналу згідно з поточним патерном"""
        generators = {
            UltrasonicPattern.CONTINUOUS: lambda d: self.generate_continuous_signal(d, self.config.base_frequency),
            UltrasonicPattern.PULSED: lambda d: self.generate_pulsed_signal(d, self.config.base_frequency),
            UltrasonicPattern.SWEPT: self.generate_swept_signal,
            UltrasonicPattern.RANDOM: self.generate_random_signal,
            UltrasonicPattern.INTERFERENCE: self.generate_interference_signal
        }
        
        return generators[self.current_pattern](duration)
    
    def _playback_loop(self):
        """Основний цикл відтворення ультразвукових сигналів"""
        print(f"📡 Початок генерації {self.current_pattern.value} ультразвуку")
        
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
            print(f"❌ Помилка відтворення ультразвуку: {e}")
        
        print("🔇 Генерацію ультразвуку зупинено")
    
    def _audio_callback(self, outdata, frames, time, status):
        """Callback для генерації ультразвукового аудіо"""
        if status:
            print(f"⚠️ Статус ультразвукового аудіо: {status}")
        
        # Генерація ультразвукового сигналу для поточного буфера
        duration = frames / self.sample_rate
        signal = self.generate_ultrasonic_signal(duration)
        
        # Заповнення вихідного буфера
        outdata[:len(signal), 0] = signal
        if len(signal) < frames:
            outdata[len(signal):, 0] = 0
    
    def start_ultrasonic(self, pattern: UltrasonicPattern = UltrasonicPattern.CONTINUOUS):
        """Запуск генерації ультразвукових сигналів"""
        if self.is_active:
            print("⚠️ Ультразвуковий генератор вже активний!")
            return
        
        self.current_pattern = pattern
        self.is_active = True
        self._stop_event.clear()
        
        # Скидання стану
        self._phase = 0.0
        self._sweep_phase = 0.0
        
        # Запуск потоку відтворення
        self._playback_thread = threading.Thread(target=self._playback_loop, daemon=True)
        self._playback_thread.start()
        
        print(f"▶️ Запущено ультразвуковий захист ({pattern.value})")
        print(f"📊 Частота: {self.config.base_frequency} Hz, Амплітуда: {self.config.amplitude:.1%}")
    
    def stop_ultrasonic(self):
        """Зупинка генерації ультразвукових сигналів"""
        if not self.is_active:
            print("⚠️ Ультразвуковий генератор не активний!")
            return
        
        print("⏹️ Зупинка ультразвукового захисту...")
        self._stop_event.set()
        
        if self._playback_thread and self._playback_thread.is_alive():
            self._playback_thread.join(timeout=3.0)
        
        self.is_active = False
        print("✅ Ультразвуковий захист зупинено")
    
    def change_pattern(self, pattern: UltrasonicPattern):
        """Зміна патерну ультразвукового сигналу"""
        self.current_pattern = pattern
        print(f"🔄 Змінено патерн на: {pattern.value}")
    
    def set_frequency(self, frequency: float):
        """Встановлення базової частоти"""
        if 15000 <= frequency <= 25000:  # Безпечний діапазон
            self.config.base_frequency = frequency
            print(f"📡 Частота встановлена: {frequency} Hz")
        else:
            print(f"⚠️ Частота {frequency} Hz поза безпечним діапазоном!")
    
    def set_amplitude(self, amplitude: float):
        """Встановлення амплітуди сигналу"""
        self.config.amplitude = max(0.0, min(1.0, amplitude))
        print(f"📊 Амплітуда встановлена: {self.config.amplitude:.1%}")
    
    def get_status(self) -> dict:
        """Отримання статусу генератора"""
        return {
            'is_active': self.is_active,
            'pattern': self.current_pattern.value,
            'base_frequency': self.config.base_frequency,
            'amplitude': self.config.amplitude,
            'frequency_range': self.config.frequency_range,
            'sample_rate': self.sample_rate
        }

# Приклад використання
if __name__ == "__main__":
    # Створення ультразвукового генератора
    ultrasonic = UltrasonicGenerator()
    
    try:
        print("🧪 Тестування ультразвукового генератора...")
        
        # Тест різних патернів
        patterns = [
            UltrasonicPattern.CONTINUOUS,
            UltrasonicPattern.PULSED,
            UltrasonicPattern.SWEPT
        ]
        
        for pattern in patterns:
            print(f"\n📡 Тестування {pattern.value} патерну...")
            ultrasonic.start_ultrasonic(pattern)
            time.sleep(5)
            ultrasonic.stop_ultrasonic()
            time.sleep(1)
        
        print("\n✅ Тестування завершено!")
        
    except KeyboardInterrupt:
        print("\n🔴 Переривання користувачем...")
    finally:
        ultrasonic.stop_ultrasonic()
