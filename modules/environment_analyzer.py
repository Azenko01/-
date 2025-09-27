"""
Модуль аналізу звукового середовища для виявлення підозрілих сигналів
Audio Environment Analysis Module for Threat Detection
"""

import numpy as np
import sounddevice as sd
import scipy.signal
import librosa
import threading
import time
from typing import Dict, List, Tuple, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import matplotlib.pyplot as plt
from collections import deque

class ThreatLevel(Enum):
    """Рівні загрози"""
    NONE = 0      # Немає загрози
    LOW = 1       # Низька загроза
    MEDIUM = 2    # Середня загроза
    HIGH = 3      # Висока загроза
    CRITICAL = 4  # Критична загроза

@dataclass
class ThreatSignature:
    """Сигнатура загрози"""
    name: str
    frequency_range: Tuple[float, float]
    duration_range: Tuple[float, float]
    amplitude_threshold: float
    pattern_type: str
    description: str

@dataclass
class DetectionEvent:
    """Подія виявлення загрози"""
    timestamp: float
    threat_type: str
    threat_level: ThreatLevel
    confidence: float
    frequency: float
    duration: float
    amplitude: float
    description: str

class EnvironmentAnalyzer:
    """Аналізатор звукового середовища для виявлення підслуховуючих пристроїв"""
    
    def __init__(self, sample_rate: int = 44100, buffer_size: int = 4096):
        self.sample_rate = sample_rate
        self.buffer_size = buffer_size
        
        self.is_monitoring = False
        self.sensitivity = 0.7  # Чутливість детектора (0.0-1.0)
        
        # Буфери для аналізу
        self.audio_buffer = deque(maxlen=self.sample_rate * 10)  # 10 секунд
        self.spectrum_history = deque(maxlen=100)  # Історія спектрів
        
        # Детектовані події
        self.detected_events = deque(maxlen=1000)
        self.threat_callbacks = []
        
        # Потоки
        self._recording_thread = None
        self._analysis_thread = None
        self._stop_event = threading.Event()
        
        # Ініціалізація сигнатур загроз
        self._init_threat_signatures()
        
        # Базові параметри середовища
        self.baseline_noise_level = 0.0
        self.baseline_spectrum = None
        self.calibration_samples = 0
        
        print("👂 Аналізатор звукового середовища ініціалізовано")
        print(f"🔊 Частота дискретизації: {self.sample_rate} Hz")
        print(f"📊 Розмір буфера: {self.buffer_size}")
    
    def _init_threat_signatures(self):
        """Ініціалізація сигнатур відомих загроз"""
        self.threat_signatures = [
            # GSM "жучки" та стільникові передавачі
            ThreatSignature(
                name="GSM_Bug",
                frequency_range=(900e6, 1800e6),  # GSM діапазони (в реальності потрібен RF аналіз)
                duration_range=(0.1, 2.0),
                amplitude_threshold=0.1,
                pattern_type="periodic",
                description="Можливий GSM передавач або 'жучок'"
            ),
            
            # Цифрові записуючі пристрої
            ThreatSignature(
                name="Digital_Recorder",
                frequency_range=(1000, 8000),
                duration_range=(0.05, 0.2),
                amplitude_threshold=0.05,
                pattern_type="click",
                description="Цифровий записуючий пристрій (клік реле/кнопки)"
            ),
            
            # Ультразвукові маяки
            ThreatSignature(
                name="Ultrasonic_Beacon",
                frequency_range=(18000, 25000),
                duration_range=(0.1, 5.0),
                amplitude_threshold=0.02,
                pattern_type="continuous",
                description="Ультразвуковий маяк або передавач"
            ),
            
            # Електронні пристрої (перетворювачі, процесори)
            ThreatSignature(
                name="Electronic_Device",
                frequency_range=(15000, 20000),
                duration_range=(1.0, float('inf')),
                amplitude_threshold=0.01,
                pattern_type="continuous",
                description="Електронний пристрій (можливо підслуховуючий)"
            ),
            
            # Радіочастотні сигнали (демодульовані)
            ThreatSignature(
                name="RF_Signal",
                frequency_range=(300, 3000),
                duration_range=(0.01, 1.0),
                amplitude_threshold=0.03,
                pattern_type="modulated",
                description="Демодульований радіочастотний сигнал"
            )
        ]
    
    def add_threat_callback(self, callback: Callable[[DetectionEvent], None]):
        """Додавання callback для сповіщень про загрози"""
        self.threat_callbacks.append(callback)
    
    def _notify_threat(self, event: DetectionEvent):
        """Сповіщення про виявлену загрозу"""
        for callback in self.threat_callbacks:
            try:
                callback(event)
            except Exception as e:
                print(f"❌ Помилка в callback: {e}")
    
    def _recording_loop(self):
        """Цикл запису аудіо з мікрофона"""
        print("🎤 Початок запису з мікрофона...")
        
        try:
            with sd.InputStream(
                samplerate=self.sample_rate,
                channels=1,
                callback=self._audio_callback,
                blocksize=self.buffer_size
            ):
                while not self._stop_event.is_set():
                    time.sleep(0.1)
        except Exception as e:
            print(f"❌ Помилка запису: {e}")
        
        print("🔇 Запис зупинено")
    
    def _audio_callback(self, indata, frames, time, status):
        """Callback для обробки вхідного аудіо"""
        if status:
            print(f"⚠️ Статус запису: {status}")
        
        # Додавання даних до буфера
        audio_data = indata[:, 0].copy()
        self.audio_buffer.extend(audio_data)
    
    def _analysis_loop(self):
        """Цикл аналізу звукового середовища"""
        print("🔍 Початок аналізу звукового середовища...")
        
        while not self._stop_event.is_set():
            try:
                if len(self.audio_buffer) >= self.buffer_size:
                    # Отримання останніх даних для аналізу
                    audio_chunk = np.array(list(self.audio_buffer)[-self.buffer_size:])
                    
                    # Аналіз аудіо
                    self._analyze_audio_chunk(audio_chunk)
                
                time.sleep(0.1)  # Аналіз кожні 100мс
                
            except Exception as e:
                print(f"❌ Помилка аналізу: {e}")
                time.sleep(1.0)
        
        print("🔍 Аналіз зупинено")
    
    def _analyze_audio_chunk(self, audio_data: np.ndarray):
        """Аналіз фрагменту аудіо"""
        # Обчислення спектру
        freqs, spectrum = scipy.signal.welch(
            audio_data, 
            fs=self.sample_rate, 
            nperseg=min(1024, len(audio_data))
        )
        
        # Збереження в історію
        self.spectrum_history.append((time.time(), freqs, spectrum))
        
        # Калібрування базового рівня (перші 50 вимірювань)
        if self.calibration_samples < 50:
            self._update_baseline(spectrum)
            self.calibration_samples += 1
            return
        
        # Детекція аномалій
        self._detect_anomalies(freqs, spectrum, audio_data)
        
        # Детекція за сигнатурами
        self._detect_by_signatures(freqs, spectrum, audio_data)
    
    def _update_baseline(self, spectrum: np.ndarray):
        """Оновлення базового рівня шуму"""
        if self.baseline_spectrum is None:
            self.baseline_spectrum = spectrum.copy()
        else:
            # Експоненціальне згладжування
            alpha = 0.1
            self.baseline_spectrum = alpha * spectrum + (1 - alpha) * self.baseline_spectrum
        
        self.baseline_noise_level = np.mean(spectrum)
    
    def _detect_anomalies(self, freqs: np.ndarray, spectrum: np.ndarray, audio_data: np.ndarray):
        """Детекція аномалій у спектрі"""
        if self.baseline_spectrum is None:
            return
        
        # Обчислення відхилення від базового спектру
        deviation = spectrum - self.baseline_spectrum
        relative_deviation = deviation / (self.baseline_spectrum + 1e-10)
        
        # Пошук піків
        peaks, properties = scipy.signal.find_peaks(
            relative_deviation,
            height=self.sensitivity,
            distance=10
        )
        
        for peak_idx in peaks:
            frequency = freqs[peak_idx]
            amplitude = spectrum[peak_idx]
            deviation_level = relative_deviation[peak_idx]
            
            # Визначення рівня загрози
            if deviation_level > 5.0:
                threat_level = ThreatLevel.CRITICAL
            elif deviation_level > 3.0:
                threat_level = ThreatLevel.HIGH
            elif deviation_level > 2.0:
                threat_level = ThreatLevel.MEDIUM
            else:
                threat_level = ThreatLevel.LOW
            
            # Створення події
            event = DetectionEvent(
                timestamp=time.time(),
                threat_type="Spectral_Anomaly",
                threat_level=threat_level,
                confidence=min(deviation_level / 5.0, 1.0),
                frequency=frequency,
                duration=len(audio_data) / self.sample_rate,
                amplitude=amplitude,
                description=f"Аномальний пік на частоті {frequency:.1f} Hz"
            )
            
            self.detected_events.append(event)
            self._notify_threat(event)
    
    def _detect_by_signatures(self, freqs: np.ndarray, spectrum: np.ndarray, audio_data: np.ndarray):
        """Детекція за відомими сигнатурами загроз"""
        for signature in self.threat_signatures:
            # Пошук у відповідному частотному діапазоні
            freq_mask = (freqs >= signature.frequency_range[0]) & (freqs <= signature.frequency_range[1])
            
            if not np.any(freq_mask):
                continue
            
            # Аналіз амплітуди в діапазоні
            range_spectrum = spectrum[freq_mask]
            max_amplitude = np.max(range_spectrum)
            
            if max_amplitude > signature.amplitude_threshold:
                # Знайдено потенційну загрозу
                peak_freq_idx = np.argmax(range_spectrum)
                peak_frequency = freqs[freq_mask][peak_freq_idx]
                
                # Визначення рівня загрози
                amplitude_ratio = max_amplitude / signature.amplitude_threshold
                if amplitude_ratio > 10:
                    threat_level = ThreatLevel.CRITICAL
                elif amplitude_ratio > 5:
                    threat_level = ThreatLevel.HIGH
                elif amplitude_ratio > 2:
                    threat_level = ThreatLevel.MEDIUM
                else:
                    threat_level = ThreatLevel.LOW
                
                # Створення події
                event = DetectionEvent(
                    timestamp=time.time(),
                    threat_type=signature.name,
                    threat_level=threat_level,
                    confidence=min(amplitude_ratio / 10.0, 1.0),
                    frequency=peak_frequency,
                    duration=len(audio_data) / self.sample_rate,
                    amplitude=max_amplitude,
                    description=signature.description
                )
                
                self.detected_events.append(event)
                self._notify_threat(event)
    
    def start_monitoring(self):
        """Запуск моніторингу звукового середовища"""
        if self.is_monitoring:
            print("⚠️ Моніторинг вже активний!")
            return
        
        self.is_monitoring = True
        self._stop_event.clear()
        
        # Скидання калібрування
        self.calibration_samples = 0
        self.baseline_spectrum = None
        
        # Запуск потоків
        self._recording_thread = threading.Thread(target=self._recording_loop, daemon=True)
        self._analysis_thread = threading.Thread(target=self._analysis_loop, daemon=True)
        
        self._recording_thread.start()
        self._analysis_thread.start()
        
        print("▶️ Моніторинг звукового середовища запущено")
        print("🔧 Калібрування базового рівня...")
    
    def stop_monitoring(self):
        """Зупинка моніторингу"""
        if not self.is_monitoring:
            print("⚠️ Моніторинг не активний!")
            return
        
        print("⏹️ Зупинка моніторингу...")
        self._stop_event.set()
        
        # Очікування завершення потоків
        if self._recording_thread and self._recording_thread.is_alive():
            self._recording_thread.join(timeout=3.0)
        
        if self._analysis_thread and self._analysis_thread.is_alive():
            self._analysis_thread.join(timeout=3.0)
        
        self.is_monitoring = False
        print("✅ Моніторинг зупинено")
    
    def get_recent_events(self, count: int = 10) -> List[DetectionEvent]:
        """Отримання останніх подій"""
        return list(self.detected_events)[-count:]
    
    def get_threat_statistics(self) -> Dict:
        """Отримання статистики загроз"""
        if not self.detected_events:
            return {"total": 0, "by_level": {}, "by_type": {}}
        
        events = list(self.detected_events)
        
        # Статистика за рівнями
        by_level = {}
        for level in ThreatLevel:
            by_level[level.name] = sum(1 for e in events if e.threat_level == level)
        
        # Статистика за типами
        by_type = {}
        for event in events:
            by_type[event.threat_type] = by_type.get(event.threat_type, 0) + 1
        
        return {
            "total": len(events),
            "by_level": by_level,
            "by_type": by_type,
            "last_24h": sum(1 for e in events if time.time() - e.timestamp < 86400)
        }
    
    def set_sensitivity(self, sensitivity: float):
        """Встановлення чутливості детектора"""
        self.sensitivity = max(0.1, min(1.0, sensitivity))
        print(f"🎯 Чутливість встановлена: {self.sensitivity:.1%}")
    
    def export_spectrum_plot(self, filename: str = "spectrum_analysis.png"):
        """Експорт графіку спектрального аналізу"""
        if not self.spectrum_history:
            print("⚠️ Немає даних для експорту")
            return
        
        # Отримання останнього спектру
        timestamp, freqs, spectrum = self.spectrum_history[-1]
        
        plt.figure(figsize=(12, 8))
        
        # Поточний спектр
        plt.subplot(2, 1, 1)
        plt.semilogy(freqs, spectrum, 'b-', label='Поточний спектр')
        if self.baseline_spectrum is not None:
            plt.semilogy(freqs, self.baseline_spectrum, 'r--', label='Базовий рівень')
        plt.xlabel('Частота (Hz)')
        plt.ylabel('Потужність')
        plt.title('Спектральний аналіз звукового середовища')
        plt.legend()
        plt.grid(True)
        
        # Історія загроз
        plt.subplot(2, 1, 2)
        if self.detected_events:
            events = list(self.detected_events)[-50:]  # Останні 50 подій
            times = [e.timestamp for e in events]
            levels = [e.threat_level.value for e in events]
            
            plt.scatter(times, levels, c=levels, cmap='Reds', alpha=0.7)
            plt.xlabel('Час')
            plt.ylabel('Рівень загрози')
            plt.title('Історія виявлених загроз')
            plt.colorbar(label='Рівень загрози')
        
        plt.tight_layout()
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"📊 Графік збережено: {filename}")
    
    def get_status(self) -> Dict:
        """Отримання статусу аналізатора"""
        return {
            'is_monitoring': self.is_monitoring,
            'sensitivity': self.sensitivity,
            'calibration_progress': min(self.calibration_samples / 50.0, 1.0),
            'buffer_size': len(self.audio_buffer),
            'events_detected': len(self.detected_events),
            'baseline_noise_level': self.baseline_noise_level
        }

# Приклад використання
if __name__ == "__main__":
    def threat_alert(event: DetectionEvent):
        """Callback для сповіщень про загрози"""
        print(f"🚨 ЗАГРОЗА: {event.threat_type}")
        print(f"   Рівень: {event.threat_level.name}")
        print(f"   Частота: {event.frequency:.1f} Hz")
        print(f"   Впевненість: {event.confidence:.1%}")
        print(f"   Опис: {event.description}")
    
    # Створення аналізатора
    analyzer = EnvironmentAnalyzer()
    analyzer.add_threat_callback(threat_alert)
    
    try:
        print("🧪 Тестування аналізатора середовища...")
        
        # Запуск моніторингу
        analyzer.start_monitoring()
        
        # Моніторинг протягом 30 секунд
        for i in range(30):
            time.sleep(1)
            if i % 10 == 0:
                status = analyzer.get_status()
                print(f"📊 Статус: {status}")
        
        # Статистика
        stats = analyzer.get_threat_statistics()
        print(f"📈 Статистика загроз: {stats}")
        
        # Експорт графіку
        analyzer.export_spectrum_plot()
        
    except KeyboardInterrupt:
        print("\n🔴 Переривання користувачем...")
    finally:
        analyzer.stop_monitoring()
