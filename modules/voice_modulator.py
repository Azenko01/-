"""
Модуль модуляції голосу в реальному часі для анонімізації
Real-time Voice Modulation Module for Anonymization
"""

import numpy as np
import sounddevice as sd
import scipy.signal
import librosa
import threading
import time
from typing import Optional, Callable, Dict, Any, Tuple
from dataclasses import dataclass
from enum import Enum
from collections import deque
import warnings
warnings.filterwarnings("ignore")

class ModulationType(Enum):
    """Типи модуляції голосу"""
    PITCH_SHIFT = "pitch_shift"          # Зміна висоти тону
    FORMANT_SHIFT = "formant_shift"      # Зміна формантів
    ROBOT_VOICE = "robot_voice"          # Роботизований голос
    WHISPER = "whisper"                  # Шепіт
    DEEP_VOICE = "deep_voice"            # Глибокий голос
    HIGH_VOICE = "high_voice"            # Високий голос
    GENDER_SWAP = "gender_swap"          # Зміна статі
    ALIEN_VOICE = "alien_voice"          # Інопланетний голос
    VOCODER = "vocoder"                  # Вокодер
    DISTORTION = "distortion"            # Спотворення

@dataclass
class ModulationConfig:
    """Конфігурація модуляції голосу"""
    modulation_type: ModulationType = ModulationType.PITCH_SHIFT
    pitch_shift_semitones: float = 0.0   # Зміна висоти в півтонах
    formant_shift_ratio: float = 1.0     # Коефіцієнт зміни формантів
    robot_carrier_freq: float = 440.0    # Частота носія для роботизації
    distortion_amount: float = 0.5       # Рівень спотворення
    vocoder_bands: int = 16              # Кількість смуг вокодера
    mix_level: float = 1.0               # Рівень змішування (0.0-1.0)
    real_time_enabled: bool = True       # Обробка в реальному часі

class VoiceModulator:
    """Модулятор голосу для анонімізації та захисту приватності"""
    
    def __init__(self, sample_rate: int = 44100, buffer_size: int = 2048):
        self.sample_rate = sample_rate
        self.buffer_size = buffer_size
        self.config = ModulationConfig()
        
        # Стан модулятора
        self.is_active = False
        self.input_device = None
        self.output_device = None
        
        # Буфери для обробки
        self.input_buffer = deque(maxlen=sample_rate * 2)  # 2 секунди
        self.output_buffer = deque(maxlen=sample_rate * 2)
        
        # Параметри для різних ефектів
        self._phase_vocoder_state = None
        self._formant_filter_state = None
        self._robot_oscillator_phase = 0.0
        
        # Потоки обробки
        self._processing_thread = None
        self._stop_event = threading.Event()
        
        # Статистика
        self.processing_stats = {
            'samples_processed': 0,
            'processing_time_ms': 0.0,
            'buffer_underruns': 0,
            'buffer_overruns': 0
        }
        
        print("🎙️ Модулятор голосу ініціалізовано")
        print(f"🔊 Частота дискретизації: {self.sample_rate} Hz")
        print(f"📊 Розмір буфера: {self.buffer_size}")
    
    def list_audio_devices(self) -> Dict[str, Any]:
        """Список доступних аудіопристроїв"""
        devices = sd.query_devices()
        input_devices = []
        output_devices = []
        
        for i, device in enumerate(devices):
            device_info = {
                'id': i,
                'name': device['name'],
                'channels': device['max_input_channels'] if 'max_input_channels' in device else device['max_output_channels'],
                'sample_rate': device['default_samplerate']
            }
            
            if device['max_input_channels'] > 0:
                input_devices.append(device_info)
            if device['max_output_channels'] > 0:
                output_devices.append(device_info)
        
        return {
            'input_devices': input_devices,
            'output_devices': output_devices,
            'default_input': sd.default.device[0],
            'default_output': sd.default.device[1]
        }
    
    def set_audio_devices(self, input_device: Optional[int] = None, 
                         output_device: Optional[int] = None):
        """Встановлення аудіопристроїв"""
        self.input_device = input_device
        self.output_device = output_device
        
        if input_device is not None:
            device_info = sd.query_devices(input_device)
            print(f"🎤 Вхідний пристрій: {device_info['name']}")
        
        if output_device is not None:
            device_info = sd.query_devices(output_device)
            print(f"🔊 Вихідний пристрій: {device_info['name']}")
    
    def apply_pitch_shift(self, audio: np.ndarray, semitones: float) -> np.ndarray:
        """Зміна висоти тону"""
        if semitones == 0.0:
            return audio
        
        # Використання librosa для зміни висоти
        try:
            shifted = librosa.effects.pitch_shift(
                audio, 
                sr=self.sample_rate, 
                n_steps=semitones,
                bins_per_octave=12
            )
            return shifted
        except Exception as e:
            print(f"⚠️ Помилка зміни висоти: {e}")
            return audio
    
    def apply_formant_shift(self, audio: np.ndarray, ratio: float) -> np.ndarray:
        """Зміна формантів (спрощена реалізація)"""
        if ratio == 1.0:
            return audio
        
        # Спектральна обробка для зміни формантів
        try:
            # FFT
            fft = np.fft.rfft(audio)
            freqs = np.fft.rfftfreq(len(audio), 1/self.sample_rate)
            
            # Зміщення спектру
            shifted_fft = np.zeros_like(fft)
            for i, freq in enumerate(freqs):
                new_freq = freq * ratio
                new_idx = np.argmin(np.abs(freqs - new_freq))
                if new_idx < len(shifted_fft):
                    shifted_fft[new_idx] = fft[i]
            
            # Зворотне FFT
            result = np.fft.irfft(shifted_fft, len(audio))
            return result
            
        except Exception as e:
            print(f"⚠️ Помилка зміни формантів: {e}")
            return audio
    
    def apply_robot_voice(self, audio: np.ndarray, carrier_freq: float) -> np.ndarray:
        """Роботизація голосу"""
        # Генерація носійної частоти
        t = np.arange(len(audio)) / self.sample_rate
        carrier = np.sin(2 * np.pi * carrier_freq * t + self._robot_oscillator_phase)
        
        # Оновлення фази для безперервності
        self._robot_oscillator_phase += 2 * np.pi * carrier_freq * len(audio) / self.sample_rate
        self._robot_oscillator_phase %= 2 * np.pi
        
        # Амплітудна модуляція
        envelope = np.abs(scipy.signal.hilbert(audio))
        robot_voice = carrier * envelope
        
        return robot_voice * 0.5  # Зменшення гучності
    
    def apply_whisper_effect(self, audio: np.ndarray) -> np.ndarray:
        """Ефект шепоту"""
        # Видалення основного тону та збереження шуму
        # Високочастотна фільтрація
        nyquist = self.sample_rate / 2
        high_freq = 2000 / nyquist
        
        b, a = scipy.signal.butter(4, high_freq, btype='high')
        whisper = scipy.signal.filtfilt(b, a, audio)
        
        # Додавання шуму
        noise = np.random.normal(0, 0.05, len(audio))
        whisper = whisper * 0.3 + noise * 0.1
        
        return whisper
    
    def apply_vocoder_effect(self, audio: np.ndarray, bands: int = 16) -> np.ndarray:
        """Ефект вокодера"""
        # Розбиття на частотні смуги
        nyquist = self.sample_rate / 2
        band_edges = np.logspace(np.log10(80), np.log10(nyquist), bands + 1)
        
        vocoded = np.zeros_like(audio)
        
        for i in range(bands):
            # Смугова фільтрація
            low_freq = band_edges[i] / nyquist
            high_freq = band_edges[i + 1] / nyquist
            
            if high_freq >= 1.0:
                high_freq = 0.99
            
            try:
                b, a = scipy.signal.butter(2, [low_freq, high_freq], btype='band')
                band_signal = scipy.signal.filtfilt(b, a, audio)
                
                # Детектування огинаючої
                envelope = np.abs(scipy.signal.hilbert(band_signal))
                
                # Генерація носійної частоти для смуги
                center_freq = np.sqrt(band_edges[i] * band_edges[i + 1])
                t = np.arange(len(audio)) / self.sample_rate
                carrier = np.sin(2 * np.pi * center_freq * t)
                
                # Модуляція
                vocoded += carrier * envelope
                
            except Exception as e:
                continue
        
        return vocoded / bands  # Нормалізація
    
    def apply_distortion(self, audio: np.ndarray, amount: float) -> np.ndarray:
        """Спотворення сигналу"""
        # Нелінійне спотворення
        gain = 1 + amount * 10
        distorted = np.tanh(audio * gain) / gain
        
        # Додавання гармонік
        harmonics = np.sin(2 * np.pi * 2 * np.arange(len(audio)) / self.sample_rate) * amount * 0.1
        distorted += harmonics
        
        return distorted
    
    def process_audio_chunk(self, audio_chunk: np.ndarray) -> np.ndarray:
        """Обробка фрагменту аудіо згідно з поточною конфігурацією"""
        if len(audio_chunk) == 0:
            return audio_chunk
        
        processed = audio_chunk.copy()
        
        try:
            # Застосування ефектів згідно з типом модуляції
            if self.config.modulation_type == ModulationType.PITCH_SHIFT:
                processed = self.apply_pitch_shift(processed, self.config.pitch_shift_semitones)
            
            elif self.config.modulation_type == ModulationType.FORMANT_SHIFT:
                processed = self.apply_formant_shift(processed, self.config.formant_shift_ratio)
            
            elif self.config.modulation_type == ModulationType.ROBOT_VOICE:
                processed = self.apply_robot_voice(processed, self.config.robot_carrier_freq)
            
            elif self.config.modulation_type == ModulationType.WHISPER:
                processed = self.apply_whisper_effect(processed)
            
            elif self.config.modulation_type == ModulationType.DEEP_VOICE:
                processed = self.apply_pitch_shift(processed, -8)  # На октаву нижче
            
            elif self.config.modulation_type == ModulationType.HIGH_VOICE:
                processed = self.apply_pitch_shift(processed, 8)   # На октаву вище
            
            elif self.config.modulation_type == ModulationType.GENDER_SWAP:
                # Комбінація зміни висоти та формантів
                processed = self.apply_pitch_shift(processed, 6)
                processed = self.apply_formant_shift(processed, 0.8)
            
            elif self.config.modulation_type == ModulationType.ALIEN_VOICE:
                # Комбінація ефектів
                processed = self.apply_pitch_shift(processed, 12)
                processed = self.apply_vocoder_effect(processed, 8)
            
            elif self.config.modulation_type == ModulationType.VOCODER:
                processed = self.apply_vocoder_effect(processed, self.config.vocoder_bands)
            
            elif self.config.modulation_type == ModulationType.DISTORTION:
                processed = self.apply_distortion(processed, self.config.distortion_amount)
            
            # Змішування з оригіналом
            if self.config.mix_level < 1.0:
                processed = processed * self.config.mix_level + audio_chunk * (1 - self.config.mix_level)
            
            # Нормалізація
            max_val = np.max(np.abs(processed))
            if max_val > 1.0:
                processed = processed / max_val
            
            return processed
            
        except Exception as e:
            print(f"❌ Помилка обробки аудіо: {e}")
            return audio_chunk
    
    def _audio_callback(self, indata, outdata, frames, time, status):
        """Callback для обробки аудіо в реальному часі"""
        if status:
            print(f"⚠️ Статус аудіо: {status}")
        
        try:
            # Обробка вхідного аудіо
            input_audio = indata[:, 0].copy()
            
            start_time = time.time()
            processed_audio = self.process_audio_chunk(input_audio)
            processing_time = (time.time() - start_time) * 1000
            
            # Оновлення статистики
            self.processing_stats['samples_processed'] += len(input_audio)
            self.processing_stats['processing_time_ms'] = processing_time
            
            # Вихідне аудіо
            outdata[:, 0] = processed_audio
            
        except Exception as e:
            print(f"❌ Помилка в audio callback: {e}")
            outdata.fill(0)
    
    def start_real_time_modulation(self):
        """Запуск модуляції голосу в реальному часі"""
        if self.is_active:
            print("⚠️ Модуляція вже активна!")
            return
        
        self.is_active = True
        
        try:
            print(f"🎙️ Запуск модуляції голосу ({self.config.modulation_type.value})")
            
            # Запуск аудіо потоку
            with sd.Stream(
                device=(self.input_device, self.output_device),
                samplerate=self.sample_rate,
                blocksize=self.buffer_size,
                channels=1,
                callback=self._audio_callback
            ):
                print("▶️ Модуляція голосу активна (Ctrl+C для зупинки)")
                while self.is_active:
                    time.sleep(0.1)
                    
        except Exception as e:
            print(f"❌ Помилка модуляції: {e}")
        finally:
            self.is_active = False
            print("🔇 Модуляція голосу зупинена")
    
    def stop_real_time_modulation(self):
        """Зупинка модуляції голосу"""
        if not self.is_active:
            print("⚠️ Модуляція не активна!")
            return
        
        print("⏹️ Зупинка модуляції голосу...")
        self.is_active = False
    
    def process_audio_file(self, input_file: str, output_file: str) -> bool:
        """Обробка аудіо файлу"""
        try:
            # Завантаження аудіо
            audio, sr = librosa.load(input_file, sr=self.sample_rate)
            print(f"📁 Завантажено: {input_file} ({len(audio)/sr:.1f} сек)")
            
            # Обробка по частинах
            chunk_size = self.buffer_size
            processed_audio = []
            
            for i in range(0, len(audio), chunk_size):
                chunk = audio[i:i + chunk_size]
                processed_chunk = self.process_audio_chunk(chunk)
                processed_audio.append(processed_chunk)
            
            # Об'єднання результату
            result = np.concatenate(processed_audio)
            
            # Збереження
            import soundfile as sf
            sf.write(output_file, result, self.sample_rate)
            
            print(f"💾 Збережено: {output_file}")
            return True
            
        except Exception as e:
            print(f"❌ Помилка обробки файлу: {e}")
            return False
    
    def set_modulation_config(self, **kwargs):
        """Оновлення конфігурації модуляції"""
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
                print(f"🔧 Оновлено {key}: {value}")
            else:
                print(f"⚠️ Невідомий параметр: {key}")
    
    def get_status(self) -> Dict[str, Any]:
        """Отримання статусу модулятора"""
        return {
            'is_active': self.is_active,
            'modulation_type': self.config.modulation_type.value,
            'sample_rate': self.sample_rate,
            'buffer_size': self.buffer_size,
            'input_device': self.input_device,
            'output_device': self.output_device,
            'processing_stats': self.processing_stats.copy()
        }

# Приклад використання
if __name__ == "__main__":
    # Створення модулятора
    modulator = VoiceModulator()
    
    try:
        print("🧪 Тестування модулятора голосу...")
        
        # Список пристроїв
        devices = modulator.list_audio_devices()
        print(f"🎤 Доступні пристрої: {len(devices['input_devices'])} вхідних, {len(devices['output_devices'])} вихідних")
        
        # Тест різних ефектів
        effects = [
            (ModulationType.PITCH_SHIFT, {'pitch_shift_semitones': 5}),
            (ModulationType.ROBOT_VOICE, {'robot_carrier_freq': 300}),
            (ModulationType.WHISPER, {}),
            (ModulationType.DEEP_VOICE, {})
        ]
        
        for effect_type, params in effects:
            print(f"\n🎭 Тестування ефекту: {effect_type.value}")
            
            # Налаштування
            modulator.set_modulation_config(modulation_type=effect_type, **params)
            
            # Тестовий сигнал
            duration = 1.0
            t = np.linspace(0, duration, int(modulator.sample_rate * duration))
            test_signal = np.sin(2 * np.pi * 440 * t) * 0.5  # Нота A4
            
            # Обробка
            processed = modulator.process_audio_chunk(test_signal)
            print(f"✅ Оброблено {len(processed)} семплів")
        
        # Статус
        status = modulator.get_status()
        print(f"\n📊 Статус модулятора: {status}")
        
        print("\n✅ Тестування завершено!")
        print("💡 Для реального використання запустіть:")
        print("   modulator.start_real_time_modulation()")
        
    except KeyboardInterrupt:
        print("\n🔴 Переривання користувачем...")
    finally:
        modulator.stop_real_time_modulation()
