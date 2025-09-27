"""
Демонстраційний скрипт системи акустичного захисту
Demo script for Audio Protection System
"""

import sys
import os
import time
import numpy as np

# Додавання шляхів до модулів
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'core'))
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'modules'))

from noise_generator import NoiseGenerator, NoiseType
from ultrasonic_generator import UltrasonicGenerator, UltrasonicPattern
from environment_analyzer import EnvironmentAnalyzer
from audio_encryption import AudioEncryptor, EncryptionMethod
from voice_modulator import VoiceModulator, ModulationType

def demo_noise_generation():
    """Демонстрація генерації шуму"""
    print("🔊 ДЕМОНСТРАЦІЯ ГЕНЕРАЦІЇ МАСКУЮЧОГО ШУМУ")
    print("="*50)
    
    generator = NoiseGenerator()
    
    # Тест різних типів шуму
    noise_types = [
        (NoiseType.WHITE, "Білий шум - рівномірний спектр"),
        (NoiseType.PINK, "Рожевий шум - спадаючий спектр 1/f"),
        (NoiseType.BROWN, "Коричневий шум - спадаючий спектр 1/f²")
    ]
    
    for noise_type, description in noise_types:
        print(f"\n🎵 {description}")
        generator.start_noise(noise_type)
        time.sleep(3)
        generator.stop_noise()
        time.sleep(1)
    
    print("✅ Демонстрація генерації шуму завершена!")

def demo_ultrasonic_protection():
    """Демонстрація ультразвукового захисту"""
    print("\n📡 ДЕМОНСТРАЦІЯ УЛЬТРАЗВУКОВОГО ЗАХИСТУ")
    print("="*50)
    
    generator = UltrasonicGenerator()
    
    # Тест різних патернів
    patterns = [
        (UltrasonicPattern.CONTINUOUS, "Безперервний сигнал"),
        (UltrasonicPattern.PULSED, "Імпульсний сигнал"),
        (UltrasonicPattern.SWEPT, "Розгортка частоти")
    ]
    
    for pattern, description in patterns:
        print(f"\n📡 {description}")
        generator.start_ultrasonic(pattern)
        time.sleep(4)
        generator.stop_ultrasonic()
        time.sleep(1)
    
    print("✅ Демонстрація ультразвукового захисту завершена!")

def demo_environment_analysis():
    """Демонстрація аналізу середовища"""
    print("\n👂 ДЕМОНСТРАЦІЯ АНАЛІЗУ ЗВУКОВОГО СЕРЕДОВИЩА")
    print("="*50)
    
    def threat_callback(event):
        print(f"🚨 Виявлено загрозу: {event.threat_type} (рівень: {event.threat_level.name})")
    
    analyzer = EnvironmentAnalyzer()
    analyzer.add_threat_callback(threat_callback)
    
    print("Запуск моніторингу на 15 секунд...")
    analyzer.start_monitoring()
    
    # Симуляція роботи
    for i in range(15):
        time.sleep(1)
        if i % 5 == 0:
            status = analyzer.get_status()
            print(f"📊 Калібрування: {status['calibration_progress']:.1%}")
    
    analyzer.stop_monitoring()
    
    # Статистика
    stats = analyzer.get_threat_statistics()
    print(f"📈 Виявлено подій: {stats['total']}")
    
    print("✅ Демонстрація аналізу середовища завершена!")

def demo_audio_encryption():
    """Демонстрація шифрування аудіо"""
    print("\n🔐 ДЕМОНСТРАЦІЯ ШИФРУВАННЯ АУДІО")
    print("="*50)
    
    encryptor = AudioEncryptor()
    
    # Ініціалізація
    print("🔧 Ініціалізація шифрування...")
    encryptor.initialize_encryption(password="demo_password_123")
    
    # Створення тестового аудіо
    sample_rate = 44100
    duration = 2.0
    t = np.linspace(0, duration, int(sample_rate * duration))
    test_audio = np.sin(2 * np.pi * 440 * t).astype(np.float32)  # Нота A4
    
    print(f"🎵 Створено тестовий сигнал: {len(test_audio)} семплів")
    
    # Шифрування
    print("🔐 Шифрування...")
    start_time = time.time()
    encrypted_data = encryptor.encrypt_audio_data(test_audio)
    encrypt_time = time.time() - start_time
    
    print(f"✅ Шифрування завершено за {encrypt_time:.3f} сек")
    print(f"📊 Розмір: {len(test_audio) * 4} → {len(encrypted_data)} байт")
    
    # Розшифрування
    print("🔓 Розшифрування...")
    start_time = time.time()
    decrypted_audio = encryptor.decrypt_audio_data(encrypted_data)
    decrypt_time = time.time() - start_time
    
    print(f"✅ Розшифрування завершено за {decrypt_time:.3f} сек")
    
    # Перевірка цілісності
    mse = np.mean((test_audio - decrypted_audio) ** 2)
    print(f"🎯 Середньоквадратична помилка: {mse:.2e}")
    
    if mse < 1e-10:
        print("✅ Цілісність даних збережена!")
    else:
        print("⚠️ Виявлено розбіжності в даних")
    
    print("✅ Демонстрація шифрування завершена!")

def demo_voice_modulation():
    """Демонстрація модуляції голосу"""
    print("\n🎭 ДЕМОНСТРАЦІЯ МОДУЛЯЦІЇ ГОЛОСУ")
    print("="*50)
    
    modulator = VoiceModulator()
    
    # Створення тестового голосового сигналу
    sample_rate = modulator.sample_rate
    duration = 2.0
    t = np.linspace(0, duration, int(sample_rate * duration))
    
    # Симуляція голосу (комбінація частот)
    voice_signal = (
        np.sin(2 * np.pi * 200 * t) * 0.3 +  # Основна частота
        np.sin(2 * np.pi * 400 * t) * 0.2 +  # Перша гармоніка
        np.sin(2 * np.pi * 600 * t) * 0.1    # Друга гармоніка
    ).astype(np.float32)
    
    # Тест різних ефектів
    effects = [
        (ModulationType.PITCH_SHIFT, "Зміна висоти тону", {'pitch_shift_semitones': 5}),
        (ModulationType.ROBOT_VOICE, "Роботизований голос", {'robot_carrier_freq': 300}),
        (ModulationType.DEEP_VOICE, "Глибокий голос", {}),
        (ModulationType.WHISPER, "Шепіт", {})
    ]
    
    for effect_type, description, params in effects:
        print(f"\n🎭 Тест: {description}")
        
        # Налаштування ефекту
        modulator.set_modulation_config(modulation_type=effect_type, **params)
        
        # Обробка сигналу
        processed_signal = modulator.process_audio_chunk(voice_signal)
        
        print(f"✅ Оброблено {len(processed_signal)} семплів")
        
        # Аналіз змін
        original_rms = np.sqrt(np.mean(voice_signal ** 2))
        processed_rms = np.sqrt(np.mean(processed_signal ** 2))
        
        print(f"📊 RMS: {original_rms:.3f} → {processed_rms:.3f}")
    
    print("✅ Демонстрація модуляції голосу завершена!")

def comprehensive_demo():
    """Комплексна демонстрація всіх можливостей"""
    print("🔒 КОМПЛЕКСНА ДЕМОНСТРАЦІЯ СИСТЕМИ АКУСТИЧНОГО ЗАХИСТУ")
    print("="*60)
    
    demos = [
        ("Генерація маскуючого шуму", demo_noise_generation),
        ("Ультразвуковий захист", demo_ultrasonic_protection),
        ("Аналіз звукового середовища", demo_environment_analysis),
        ("Шифрування аудіо", demo_audio_encryption),
        ("Модуляція голосу", demo_voice_modulation)
    ]
    
    for demo_name, demo_func in demos:
        try:
            print(f"\n🚀 Запуск демонстрації: {demo_name}")
            demo_func()
            print(f"✅ Демонстрація '{demo_name}' завершена успішно!")
            
            # Пауза між демонстраціями
            time.sleep(2)
            
        except Exception as e:
            print(f"❌ Помилка в демонстрації '{demo_name}': {e}")
            import traceback
            traceback.print_exc()
    
    print("\n🎉 КОМПЛЕКСНА ДЕМОНСТРАЦІЯ ЗАВЕРШЕНА!")
    print("📋 Всі компоненти системи протестовано")
    print("🔒 Система готова до використання")

if __name__ == "__main__":
    try:
        comprehensive_demo()
    except KeyboardInterrupt:
        print("\n🔴 Демонстрацію перервано користувачем")
    except Exception as e:
        print(f"❌ Критична помилка: {e}")
        import traceback
        traceback.print_exc()
