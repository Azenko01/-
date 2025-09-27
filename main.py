"""
Головний інтерфейс системи акустичного захисту
Main Control Interface for Audio Protection System
"""

import sys
import os
import time
import threading
from typing import Optional, Dict, Any
import argparse

# Додавання шляху до модулів
sys.path.append(os.path.join(os.path.dirname(__file__), 'core'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'modules'))

# Імпорт модулів системи
from audio_protection_system import AudioProtectionSystem, SystemConfig, ProtectionMode
from noise_generator import NoiseGenerator, NoiseType
from ultrasonic_generator import UltrasonicGenerator, UltrasonicPattern
from environment_analyzer import EnvironmentAnalyzer, ThreatLevel
from audio_encryption import AudioEncryptor, EncryptionMethod, EncryptionConfig
from voice_modulator import VoiceModulator, ModulationType

class AudioProtectionInterface:
    """Головний інтерфейс управління системою акустичного захисту"""
    
    def __init__(self):
        # Ініціалізація компонентів
        self.protection_system = None
        self.noise_generator = NoiseGenerator()
        self.ultrasonic_generator = UltrasonicGenerator()
        self.environment_analyzer = EnvironmentAnalyzer()
        self.audio_encryptor = AudioEncryptor()
        self.voice_modulator = VoiceModulator()
        
        # Стан системи
        self.is_running = False
        self.current_mode = ProtectionMode.PASSIVE
        
        # Налаштування callback'ів
        self.environment_analyzer.add_threat_callback(self._on_threat_detected)
        
        print("🔒 Система акустичного захисту готова до роботи")
        self._print_banner()
    
    def _print_banner(self):
        """Виведення банера системи"""
        banner = """
╔══════════════════════════════════════════════════════════════╗
║                 СИСТЕМА АКУСТИЧНОГО ЗАХИСТУ                  ║
║                  Audio Protection System                     ║
╠══════════════════════════════════════════════════════════════╣
║  🔊 Генерація маскуючого шуму                               ║
║  📡 Ультразвукові сигнали                                   ║
║  👂 Аналіз звукового середовища                             ║
║  🔐 Шифрування аудіо                                        ║
║  🎭 Модуляція голосу                                        ║
╚══════════════════════════════════════════════════════════════╝
        """
        print(banner)
    
    def _on_threat_detected(self, event):
        """Обробка виявленої загрози"""
        print(f"\n🚨 ЗАГРОЗА ВИЯВЛЕНА!")
        print(f"   Тип: {event.threat_type}")
        print(f"   Рівень: {event.threat_level.name}")
        print(f"   Частота: {event.frequency:.1f} Hz")
        print(f"   Впевненість: {event.confidence:.1%}")
        print(f"   Опис: {event.description}")
        
        # Автоматична реакція на критичні загрози
        if event.threat_level == ThreatLevel.CRITICAL:
            print("🛡️ Активація екстреного захисту...")
            self._activate_emergency_protection()
    
    def _activate_emergency_protection(self):
        """Активація екстреного захисту"""
        try:
            # Запуск максимального захисту
            if not self.noise_generator.is_playing:
                self.noise_generator.start_noise(NoiseType.WHITE)
                self.noise_generator.set_volume(0.8)
            
            if not self.ultrasonic_generator.is_active:
                self.ultrasonic_generator.start_ultrasonic(UltrasonicPattern.INTERFERENCE)
                self.ultrasonic_generator.set_amplitude(0.9)
            
            print("✅ Екстрений захист активовано!")
            
        except Exception as e:
            print(f"❌ Помилка активації екстреного захисту: {e}")
    
    def show_main_menu(self):
        """Відображення головного меню"""
        while True:
            print("\n" + "="*60)
            print("🔒 ГОЛОВНЕ МЕНЮ СИСТЕМИ АКУСТИЧНОГО ЗАХИСТУ")
            print("="*60)
            print("1. 🔊 Управління маскуючим шумом")
            print("2. 📡 Управління ультразвуковим захистом")
            print("3. 👂 Моніторинг звукового середовища")
            print("4. 🔐 Шифрування аудіо")
            print("5. 🎭 Модуляція голосу")
            print("6. ⚙️  Налаштування системи")
            print("7. 📊 Статистика та звіти")
            print("8. 🧪 Тестування компонентів")
            print("9. ❓ Довідка")
            print("0. 🚪 Вихід")
            print("-"*60)
            
            choice = input("Оберіть опцію (0-9): ").strip()
            
            if choice == '1':
                self._noise_menu()
            elif choice == '2':
                self._ultrasonic_menu()
            elif choice == '3':
                self._monitoring_menu()
            elif choice == '4':
                self._encryption_menu()
            elif choice == '5':
                self._voice_modulation_menu()
            elif choice == '6':
                self._settings_menu()
            elif choice == '7':
                self._statistics_menu()
            elif choice == '8':
                self._testing_menu()
            elif choice == '9':
                self._show_help()
            elif choice == '0':
                self._shutdown_system()
                break
            else:
                print("❌ Невірний вибір! Спробуйте ще раз.")
    
    def _noise_menu(self):
        """Меню управління маскуючим шумом"""
        while True:
            print("\n🔊 УПРАВЛІННЯ МАСКУЮЧИМ ШУМОМ")
            print("-"*40)
            status = self.noise_generator.get_status()
            print(f"Статус: {'🟢 Активний' if status['is_playing'] else '🔴 Неактивний'}")
            print(f"Тип шуму: {status['noise_type']}")
            print(f"Гучність: {status['volume']:.1%}")
            print("-"*40)
            print("1. ▶️  Запустити шум")
            print("2. ⏹️  Зупинити шум")
            print("3. 🔄 Змінити тип шуму")
            print("4. 🔊 Налаштувати гучність")
            print("0. ⬅️  Назад")
            
            choice = input("Оберіть опцію: ").strip()
            
            if choice == '1':
                self._start_noise()
            elif choice == '2':
                self.noise_generator.stop_noise()
            elif choice == '3':
                self._change_noise_type()
            elif choice == '4':
                self._adjust_noise_volume()
            elif choice == '0':
                break
    
    def _start_noise(self):
        """Запуск маскуючого шуму"""
        print("\nОберіть тип шуму:")
        print("1. Білий шум")
        print("2. Рожевий шум")
        print("3. Коричневий шум")
        print("4. Блакитний шум")
        print("5. Фіолетовий шум")
        
        choice = input("Тип шуму (1-5): ").strip()
        
        noise_types = {
            '1': NoiseType.WHITE,
            '2': NoiseType.PINK,
            '3': NoiseType.BROWN,
            '4': NoiseType.BLUE,
            '5': NoiseType.VIOLET
        }
        
        if choice in noise_types:
            self.noise_generator.start_noise(noise_types[choice])
        else:
            print("❌ Невірний вибір!")
    
    def _change_noise_type(self):
        """Зміна типу шуму"""
        if not self.noise_generator.is_playing:
            print("⚠️ Спочатку запустіть генератор шуму!")
            return
        
        self._start_noise()  # Використовуємо той же код
    
    def _adjust_noise_volume(self):
        """Налаштування гучності шуму"""
        try:
            volume = float(input("Введіть гучність (0.0-1.0): "))
            self.noise_generator.set_volume(volume)
        except ValueError:
            print("❌ Невірне значення гучності!")
    
    def _ultrasonic_menu(self):
        """Меню управління ультразвуковим захистом"""
        while True:
            print("\n📡 УПРАВЛІННЯ УЛЬТРАЗВУКОВИМ ЗАХИСТОМ")
            print("-"*45)
            status = self.ultrasonic_generator.get_status()
            print(f"Статус: {'🟢 Активний' if status['is_active'] else '🔴 Неактивний'}")
            print(f"Патерн: {status['pattern']}")
            print(f"Частота: {status['base_frequency']} Hz")
            print(f"Амплітуда: {status['amplitude']:.1%}")
            print("-"*45)
            print("1. ▶️  Запустити ультразвук")
            print("2. ⏹️  Зупинити ультразвук")
            print("3. 🔄 Змінити патерн")
            print("4. 📡 Налаштувати частоту")
            print("5. 📊 Налаштувати амплітуду")
            print("0. ⬅️  Назад")
            
            choice = input("Оберіть опцію: ").strip()
            
            if choice == '1':
                self._start_ultrasonic()
            elif choice == '2':
                self.ultrasonic_generator.stop_ultrasonic()
            elif choice == '3':
                self._change_ultrasonic_pattern()
            elif choice == '4':
                self._adjust_ultrasonic_frequency()
            elif choice == '5':
                self._adjust_ultrasonic_amplitude()
            elif choice == '0':
                break
    
    def _start_ultrasonic(self):
        """Запуск ультразвукового захисту"""
        print("\nОберіть патерн:")
        print("1. Безперервний")
        print("2. Імпульсний")
        print("3. Розгортка частоти")
        print("4. Випадковий")
        print("5. Інтерференційний")
        
        choice = input("Патерн (1-5): ").strip()
        
        patterns = {
            '1': UltrasonicPattern.CONTINUOUS,
            '2': UltrasonicPattern.PULSED,
            '3': UltrasonicPattern.SWEPT,
            '4': UltrasonicPattern.RANDOM,
            '5': UltrasonicPattern.INTERFERENCE
        }
        
        if choice in patterns:
            self.ultrasonic_generator.start_ultrasonic(patterns[choice])
        else:
            print("❌ Невірний вибір!")
    
    def _change_ultrasonic_pattern(self):
        """Зміна патерну ультразвуку"""
        if not self.ultrasonic_generator.is_active:
            print("⚠️ Спочатку запустіть ультразвуковий генератор!")
            return
        
        self._start_ultrasonic()
    
    def _adjust_ultrasonic_frequency(self):
        """Налаштування частоти ультразвуку"""
        try:
            freq = float(input("Введіть частоту (15000-25000 Hz): "))
            self.ultrasonic_generator.set_frequency(freq)
        except ValueError:
            print("❌ Невірне значення частоти!")
    
    def _adjust_ultrasonic_amplitude(self):
        """Налаштування амплітуди ультразвуку"""
        try:
            amp = float(input("Введіть амплітуду (0.0-1.0): "))
            self.ultrasonic_generator.set_amplitude(amp)
        except ValueError:
            print("❌ Невірне значення амплітуди!")
    
    def _monitoring_menu(self):
        """Меню моніторингу звукового середовища"""
        while True:
            print("\n👂 МОНІТОРИНГ ЗВУКОВОГО СЕРЕДОВИЩА")
            print("-"*45)
            status = self.environment_analyzer.get_status()
            print(f"Статус: {'🟢 Активний' if status['is_monitoring'] else '🔴 Неактивний'}")
            print(f"Чутливість: {status['sensitivity']:.1%}")
            print(f"Калібрування: {status['calibration_progress']:.1%}")
            print(f"Подій виявлено: {status['events_detected']}")
            print("-"*45)
            print("1. ▶️  Запустити моніторинг")
            print("2. ⏹️  Зупинити моніторинг")
            print("3. 🎯 Налаштувати чутливість")
            print("4. 📊 Переглянути останні події")
            print("5. 📈 Статистика загроз")
            print("6. 📋 Експорт звіту")
            print("0. ⬅️  Назад")
            
            choice = input("Оберіть опцію: ").strip()
            
            if choice == '1':
                self.environment_analyzer.start_monitoring()
            elif choice == '2':
                self.environment_analyzer.stop_monitoring()
            elif choice == '3':
                self._adjust_monitoring_sensitivity()
            elif choice == '4':
                self._show_recent_events()
            elif choice == '5':
                self._show_threat_statistics()
            elif choice == '6':
                self._export_monitoring_report()
            elif choice == '0':
                break
    
    def _adjust_monitoring_sensitivity(self):
        """Налаштування чутливості моніторингу"""
        try:
            sensitivity = float(input("Введіть чутливість (0.1-1.0): "))
            self.environment_analyzer.set_sensitivity(sensitivity)
        except ValueError:
            print("❌ Невірне значення чутливості!")
    
    def _show_recent_events(self):
        """Відображення останніх подій"""
        events = self.environment_analyzer.get_recent_events(20)
        
        if not events:
            print("📭 Немає виявлених подій")
            return
        
        print(f"\n📋 ОСТАННІ {len(events)} ПОДІЙ:")
        print("-"*80)
        print(f"{'Час':<12} {'Тип':<20} {'Рівень':<10} {'Частота':<10} {'Впевненість':<12}")
        print("-"*80)
        
        for event in events[-10:]:  # Останні 10
            timestamp = time.strftime("%H:%M:%S", time.localtime(event.timestamp))
            print(f"{timestamp:<12} {event.threat_type:<20} {event.threat_level.name:<10} "
                  f"{event.frequency:<10.1f} {event.confidence:<12.1%}")
    
    def _show_threat_statistics(self):
        """Відображення статистики загроз"""
        stats = self.environment_analyzer.get_threat_statistics()
        
        print(f"\n📈 СТАТИСТИКА ЗАГРОЗ:")
        print("-"*40)
        print(f"Всього подій: {stats['total']}")
        print(f"За останні 24 години: {stats['last_24h']}")
        
        print("\nЗа рівнями загрози:")
        for level, count in stats['by_level'].items():
            if count > 0:
                print(f"  {level}: {count}")
        
        print("\nЗа типами:")
        for threat_type, count in stats['by_type'].items():
            print(f"  {threat_type}: {count}")
    
    def _export_monitoring_report(self):
        """Експорт звіту моніторингу"""
        filename = f"monitoring_report_{int(time.time())}.png"
        self.environment_analyzer.export_spectrum_plot(filename)
        print(f"📊 Звіт експортовано: {filename}")
    
    def _encryption_menu(self):
        """Меню шифрування аудіо"""
        while True:
            print("\n🔐 ШИФРУВАННЯ АУДІО")
            print("-"*30)
            stats = self.audio_encryptor.get_encryption_stats()
            print(f"Статус: {'🟢 Ініціалізовано' if stats['is_initialized'] else '🔴 Не ініціалізовано'}")
            print(f"Метод: {stats['method']}")
            print(f"Операцій: {stats['stats']['operations_count']}")
            print("-"*30)
            print("1. 🔧 Ініціалізувати шифрування")
            print("2. 🔐 Зашифрувати файл")
            print("3. 🔓 Розшифрувати файл")
            print("4. ⚙️  Змінити метод шифрування")
            print("5. 📊 Статистика шифрування")
            print("0. ⬅️  Назад")
            
            choice = input("Оберіть опцію: ").strip()
            
            if choice == '1':
                self._initialize_encryption()
            elif choice == '2':
                self._encrypt_file()
            elif choice == '3':
                self._decrypt_file()
            elif choice == '4':
                self._change_encryption_method()
            elif choice == '5':
                self._show_encryption_stats()
            elif choice == '0':
                break
    
    def _initialize_encryption(self):
        """Ініціалізація шифрування"""
        password = input("Введіть пароль (або Enter для автогенерації): ").strip()
        if not password:
            password = None
        
        try:
            keys = self.audio_encryptor.initialize_encryption(password)
            print("✅ Шифрування ініціалізовано!")
            
            if 'symmetric_key' in keys:
                print("🔑 Симетричний ключ згенеровано")
            if 'private_key' in keys:
                print("🔐 RSA ключі згенеровано")
                
        except Exception as e:
            print(f"❌ Помилка ініціалізації: {e}")
    
    def _encrypt_file(self):
        """Шифрування файлу"""
        input_file = input("Шлях до вхідного файлу: ").strip()
        output_file = input("Шлях до вихідного файлу: ").strip()
        
        if not output_file:
            output_file = input_file + ".encrypted"
        
        success = self.audio_encryptor.encrypt_audio_file(input_file, output_file)
        if success:
            print("✅ Файл успішно зашифровано!")
        else:
            print("❌ Помилка шифрування файлу!")
    
    def _decrypt_file(self):
        """Розшифрування файлу"""
        input_file = input("Шлях до зашифрованого файлу: ").strip()
        output_file = input("Шлях до вихідного файлу: ").strip()
        
        if not output_file:
            output_file = input_file.replace(".encrypted", "_decrypted.wav")
        
        success = self.audio_encryptor.decrypt_audio_file(input_file, output_file)
        if success:
            print("✅ Файл успішно розшифровано!")
        else:
            print("❌ Помилка розшифрування файлу!")
    
    def _change_encryption_method(self):
        """Зміна методу шифрування"""
        print("\nОберіть метод шифрування:")
        print("1. AES-256-GCM")
        print("2. AES-256-CBC")
        print("3. RSA-2048")
        print("4. RSA-4096")
        print("5. Гібридне (RSA + AES)")
        
        choice = input("Метод (1-5): ").strip()
        
        methods = {
            '1': EncryptionMethod.AES_256_GCM,
            '2': EncryptionMethod.AES_256_CBC,
            '3': EncryptionMethod.RSA_2048,
            '4': EncryptionMethod.RSA_4096,
            '5': EncryptionMethod.HYBRID
        }
        
        if choice in methods:
            config = EncryptionConfig(method=methods[choice])
            self.audio_encryptor = AudioEncryptor(config)
            print(f"✅ Метод змінено на: {methods[choice].value}")
        else:
            print("❌ Невірний вибір!")
    
    def _show_encryption_stats(self):
        """Відображення статистики шифрування"""
        stats = self.audio_encryptor.get_encryption_stats()
        
        print(f"\n📊 СТАТИСТИКА ШИФРУВАННЯ:")
        print("-"*40)
        print(f"Метод: {stats['method']}")
        print(f"Ініціалізовано: {'Так' if stats['is_initialized'] else 'Ні'}")
        print(f"Операцій виконано: {stats['stats']['operations_count']}")
        print(f"Байт зашифровано: {stats['stats']['bytes_encrypted']:,}")
        print(f"Байт розшифровано: {stats['stats']['bytes_decrypted']:,}")
        print(f"Помилок: {stats['stats']['errors_count']}")
    
    def _voice_modulation_menu(self):
        """Меню модуляції голосу"""
        while True:
            print("\n🎭 МОДУЛЯЦІЯ ГОЛОСУ")
            print("-"*30)
            status = self.voice_modulator.get_status()
            print(f"Статус: {'🟢 Активний' if status['is_active'] else '🔴 Неактивний'}")
            print(f"Ефект: {status['modulation_type']}")
            print("-"*30)
            print("1. ▶️  Запустити модуляцію")
            print("2. ⏹️  Зупинити модуляцію")
            print("3. 🎭 Змінити ефект")
            print("4. 🎤 Налаштувати пристрої")
            print("5. 📁 Обробити файл")
            print("6. 📊 Статус модулятора")
            print("0. ⬅️  Назад")
            
            choice = input("Оберіть опцію: ").strip()
            
            if choice == '1':
                self._start_voice_modulation()
            elif choice == '2':
                self.voice_modulator.stop_real_time_modulation()
            elif choice == '3':
                self._change_voice_effect()
            elif choice == '4':
                self._setup_audio_devices()
            elif choice == '5':
                self._process_voice_file()
            elif choice == '6':
                self._show_voice_modulator_status()
            elif choice == '0':
                break
    
    def _start_voice_modulation(self):
        """Запуск модуляції голосу"""
        print("🎭 Запуск модуляції голосу в реальному часі...")
        print("⚠️ Натисніть Ctrl+C для зупинки")
        
        try:
            self.voice_modulator.start_real_time_modulation()
        except KeyboardInterrupt:
            print("\n🔴 Модуляцію зупинено користувачем")
            self.voice_modulator.stop_real_time_modulation()
    
    def _change_voice_effect(self):
        """Зміна ефекту модуляції голосу"""
        print("\nОберіть ефект:")
        print("1. Зміна висоти тону")
        print("2. Роботизований голос")
        print("3. Шепіт")
        print("4. Глибокий голос")
        print("5. Високий голос")
        print("6. Зміна статі")
        print("7. Інопланетний голос")
        print("8. Вокодер")
        print("9. Спотворення")
        
        choice = input("Ефект (1-9): ").strip()
        
        effects = {
            '1': ModulationType.PITCH_SHIFT,
            '2': ModulationType.ROBOT_VOICE,
            '3': ModulationType.WHISPER,
            '4': ModulationType.DEEP_VOICE,
            '5': ModulationType.HIGH_VOICE,
            '6': ModulationType.GENDER_SWAP,
            '7': ModulationType.ALIEN_VOICE,
            '8': ModulationType.VOCODER,
            '9': ModulationType.DISTORTION
        }
        
        if choice in effects:
            self.voice_modulator.set_modulation_config(modulation_type=effects[choice])
            
            # Додаткові налаштування для деяких ефектів
            if choice == '1':  # Зміна висоти
                try:
                    semitones = float(input("Зміна в півтонах (-12 до +12): "))
                    self.voice_modulator.set_modulation_config(pitch_shift_semitones=semitones)
                except ValueError:
                    pass
            
            print(f"✅ Ефект змінено на: {effects[choice].value}")
        else:
            print("❌ Невірний вибір!")
    
    def _setup_audio_devices(self):
        """Налаштування аудіопристроїв"""
        devices = self.voice_modulator.list_audio_devices()
        
        print("\n🎤 ВХІДНІ ПРИСТРОЇ:")
        for device in devices['input_devices']:
            print(f"  {device['id']}: {device['name']}")
        
        print("\n🔊 ВИХІДНІ ПРИСТРОЇ:")
        for device in devices['output_devices']:
            print(f"  {device['id']}: {device['name']}")
        
        try:
            input_id = input(f"\nВхідний пристрій (поточний: {devices['default_input']}): ").strip()
            output_id = input(f"Вихідний пристрій (поточний: {devices['default_output']}): ").strip()
            
            input_device = int(input_id) if input_id else None
            output_device = int(output_id) if output_id else None
            
            self.voice_modulator.set_audio_devices(input_device, output_device)
            
        except ValueError:
            print("❌ Невірний ID пристрою!")
    
    def _process_voice_file(self):
        """Обробка голосового файлу"""
        input_file = input("Шлях до вхідного файлу: ").strip()
        output_file = input("Шлях до вихідного файлу: ").strip()
        
        if not output_file:
            output_file = input_file.replace(".wav", "_modulated.wav")
        
        success = self.voice_modulator.process_audio_file(input_file, output_file)
        if success:
            print("✅ Файл успішно оброблено!")
        else:
            print("❌ Помилка обробки файлу!")
    
    def _show_voice_modulator_status(self):
        """Відображення статусу модулятора голосу"""
        status = self.voice_modulator.get_status()
        
        print(f"\n📊 СТАТУС МОДУЛЯТОРА ГОЛОСУ:")
        print("-"*40)
        print(f"Активний: {'Так' if status['is_active'] else 'Ні'}")
        print(f"Ефект: {status['modulation_type']}")
        print(f"Частота дискретизації: {status['sample_rate']} Hz")
        print(f"Розмір буфера: {status['buffer_size']}")
        print(f"Вхідний пристрій: {status['input_device']}")
        print(f"Вихідний пристрій: {status['output_device']}")
        
        stats = status['processing_stats']
        print(f"Семплів оброблено: {stats['samples_processed']:,}")
        print(f"Час обробки: {stats['processing_time_ms']:.2f} мс")
    
    def _settings_menu(self):
        """Меню налаштувань системи"""
        print("\n⚙️ НАЛАШТУВАННЯ СИСТЕМИ")
        print("Функція в розробці...")
        input("Натисніть Enter для продовження...")
    
    def _statistics_menu(self):
        """Меню статистики та звітів"""
        print("\n📊 СТАТИСТИКА ТА ЗВІТИ")
        print("-"*40)
        
        # Загальна статистика
        print("🔊 Генератор шуму:")
        noise_status = self.noise_generator.get_status()
        print(f"  Статус: {'Активний' if noise_status['is_playing'] else 'Неактивний'}")
        
        print("\n📡 Ультразвуковий генератор:")
        ultra_status = self.ultrasonic_generator.get_status()
        print(f"  Статус: {'Активний' if ultra_status['is_active'] else 'Неактивний'}")
        
        print("\n👂 Аналізатор середовища:")
        env_status = self.environment_analyzer.get_status()
        print(f"  Статус: {'Активний' if env_status['is_monitoring'] else 'Неактивний'}")
        print(f"  Подій виявлено: {env_status['events_detected']}")
        
        print("\n🔐 Шифрування:")
        enc_stats = self.audio_encryptor.get_encryption_stats()
        print(f"  Операцій: {enc_stats['stats']['operations_count']}")
        
        print("\n🎭 Модулятор голосу:")
        voice_status = self.voice_modulator.get_status()
        print(f"  Статус: {'Активний' if voice_status['is_active'] else 'Неактивний'}")
        
        input("\nНатисніть Enter для продовження...")
    
    def _testing_menu(self):
        """Меню тестування компонентів"""
        print("\n🧪 ТЕСТУВАННЯ КОМПОНЕНТІВ")
        print("-"*35)
        print("1. 🔊 Тест генератора шуму")
        print("2. 📡 Тест ультразвукового генератора")
        print("3. 👂 Тест аналізатора середовища")
        print("4. 🔐 Тест шифрування")
        print("5. 🎭 Тест модулятора голосу")
        print("6. 🔄 Комплексний тест")
        print("0. ⬅️  Назад")
        
        choice = input("Оберіть тест: ").strip()
        
        if choice == '1':
            self._test_noise_generator()
        elif choice == '2':
            self._test_ultrasonic_generator()
        elif choice == '3':
            self._test_environment_analyzer()
        elif choice == '4':
            self._test_encryption()
        elif choice == '5':
            self._test_voice_modulator()
        elif choice == '6':
            self._comprehensive_test()
        elif choice == '0':
            return
    
    def _test_noise_generator(self):
        """Тест генератора шуму"""
        print("\n🧪 Тестування генератора шуму...")
        
        noise_types = [NoiseType.WHITE, NoiseType.PINK, NoiseType.BROWN]
        
        for noise_type in noise_types:
            print(f"Тест {noise_type.value} шуму...")
            self.noise_generator.start_noise(noise_type)
            time.sleep(2)
            self.noise_generator.stop_noise()
            time.sleep(0.5)
        
        print("✅ Тест генератора шуму завершено!")
    
    def _test_ultrasonic_generator(self):
        """Тест ультразвукового генератора"""
        print("\n🧪 Тестування ультразвукового генератора...")
        
        patterns = [UltrasonicPattern.CONTINUOUS, UltrasonicPattern.PULSED]
        
        for pattern in patterns:
            print(f"Тест {pattern.value} патерну...")
            self.ultrasonic_generator.start_ultrasonic(pattern)
            time.sleep(3)
            self.ultrasonic_generator.stop_ultrasonic()
            time.sleep(0.5)
        
        print("✅ Тест ультразвукового генератора завершено!")
    
    def _test_environment_analyzer(self):
        """Тест аналізатора середовища"""
        print("\n🧪 Тестування аналізатора середовища...")
        
        self.environment_analyzer.start_monitoring()
        print("Моніторинг активний протягом 10 секунд...")
        time.sleep(10)
        self.environment_analyzer.stop_monitoring()
        
        stats = self.environment_analyzer.get_threat_statistics()
        print(f"Виявлено подій: {stats['total']}")
        
        print("✅ Тест аналізатора середовища завершено!")
    
    def _test_encryption(self):
        """Тест шифрування"""
        print("\n🧪 Тестування шифрування...")
        
        # Ініціалізація
        self.audio_encryptor.initialize_encryption()
        
        # Тестові дані
        import numpy as np
        test_audio = np.random.random(1000).astype(np.float32)
        
        # Шифрування
        encrypted = self.audio_encryptor.encrypt_audio_data(test_audio)
        print(f"Зашифровано: {len(test_audio)} → {len(encrypted)} байт")
        
        # Розшифрування
        decrypted = self.audio_encryptor.decrypt_audio_data(encrypted)
        print(f"Розшифровано: {len(decrypted)} семплів")
        
        # Перевірка цілісності
        mse = np.mean((test_audio - decrypted) ** 2)
        print(f"Помилка: {mse:.2e}")
        
        print("✅ Тест шифрування завершено!")
    
    def _test_voice_modulator(self):
        """Тест модулятора голосу"""
        print("\n🧪 Тестування модулятора голосу...")
        
        # Тестовий сигнал
        import numpy as np
        duration = 1.0
        sample_rate = self.voice_modulator.sample_rate
        t = np.linspace(0, duration, int(sample_rate * duration))
        test_signal = np.sin(2 * np.pi * 440 * t).astype(np.float32)
        
        effects = [ModulationType.PITCH_SHIFT, ModulationType.ROBOT_VOICE]
        
        for effect in effects:
            print(f"Тест ефекту {effect.value}...")
            self.voice_modulator.set_modulation_config(modulation_type=effect)
            processed = self.voice_modulator.process_audio_chunk(test_signal)
            print(f"Оброблено {len(processed)} семплів")
        
        print("✅ Тест модулятора голосу завершено!")
    
    def _comprehensive_test(self):
        """Комплексний тест всіх компонентів"""
        print("\n🧪 КОМПЛЕКСНИЙ ТЕСТ СИСТЕМИ")
        print("="*50)
        
        tests = [
            ("Генератор шуму", self._test_noise_generator),
            ("Ультразвуковий генератор", self._test_ultrasonic_generator),
            ("Аналізатор середовища", self._test_environment_analyzer),
            ("Шифрування", self._test_encryption),
            ("Модулятор голосу", self._test_voice_modulator)
        ]
        
        passed = 0
        for test_name, test_func in tests:
            try:
                print(f"\n🔄 Тестування: {test_name}")
                test_func()
                passed += 1
            except Exception as e:
                print(f"❌ Помилка в тесті {test_name}: {e}")
        
        print(f"\n📊 РЕЗУЛЬТАТИ ТЕСТУВАННЯ:")
        print(f"Пройдено: {passed}/{len(tests)} тестів")
        print(f"Успішність: {passed/len(tests)*100:.1f}%")
        
        if passed == len(tests):
            print("🎉 Всі тести пройдено успішно!")
        else:
            print("⚠️ Деякі тести не пройдено. Перевірте конфігурацію.")
    
    def _show_help(self):
        """Відображення довідки"""
        help_text = """
🔒 СИСТЕМА АКУСТИЧНОГО ЗАХИСТУ - ДОВІДКА

📋 ОСНОВНІ ФУНКЦІЇ:
• Генерація маскуючого шуму (білий, рожевий, коричневий)
• Ультразвукові сигнали для блокування мікрофонів
• Аналіз звукового середовища та виявлення загроз
• Шифрування аудіо-потоків (AES, RSA, гібридне)
• Модуляція голосу в реальному часі

🎯 РЕЖИМИ ЗАХИСТУ:
• PASSIVE - Тільки моніторинг середовища
• ACTIVE - Активний захист з маскуючим шумом
• STEALTH - Прихований режим з ультразвуком
• FULL - Повний захист (всі засоби)

⚠️ ВАЖЛИВО:
• Використовуйте систему відповідально
• Дотримуйтесь місцевого законодавства
• Регулярно оновлюйте сигнатури загроз
• Калібруйте систему перед використанням

📞 ПІДТРИМКА:
• Документація: README.md
• Приклади: examples/
• Налаштування: config/
        """
        print(help_text)
        input("\nНатисніть Enter для продовження...")
    
    def _shutdown_system(self):
        """Завершення роботи системи"""
        print("\n🔄 Завершення роботи системи...")
        
        # Зупинка всіх компонентів
        try:
            if self.noise_generator.is_playing:
                self.noise_generator.stop_noise()
            
            if self.ultrasonic_generator.is_active:
                self.ultrasonic_generator.stop_ultrasonic()
            
            if self.environment_analyzer.is_monitoring:
                self.environment_analyzer.stop_monitoring()
            
            if self.voice_modulator.is_active:
                self.voice_modulator.stop_real_time_modulation()
            
            print("✅ Всі компоненти зупинено")
            
        except Exception as e:
            print(f"⚠️ Помилка при завершенні: {e}")
        
        print("🔒 Система акустичного захисту завершила роботу")
        print("Дякуємо за використання!")

def main():
    """Головна функція"""
    parser = argparse.ArgumentParser(description="Система акустичного захисту")
    parser.add_argument('--mode', choices=['passive', 'active', 'stealth', 'full'], 
                       default='passive', help='Режим захисту')
    parser.add_argument('--auto-start', action='store_true', 
                       help='Автоматичний запуск захисту')
    parser.add_argument('--config', help='Файл конфігурації')
    
    args = parser.parse_args()
    
    try:
        # Створення інтерфейсу
        interface = AudioProtectionInterface()
        
        # Автоматичний запуск (якщо потрібно)
        if args.auto_start:
            print(f"🚀 Автоматичний запуск в режимі: {args.mode}")
            # Тут можна додати логіку автозапуску
        
        # Запуск головного меню
        interface.show_main_menu()
        
    except KeyboardInterrupt:
        print("\n🔴 Переривання користувачем")
    except Exception as e:
        print(f"❌ Критична помилка: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("👋 До побачення!")

if __name__ == "__main__":
    main()
