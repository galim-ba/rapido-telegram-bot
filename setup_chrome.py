import os
import platform

def check_system():
    print("🔍 Проверяем систему...")
    print(f"Система: {platform.system()}")
    print(f"Архитектура: {platform.machine()}")
    
    # Для Linux в облаке
    if platform.system() == "Linux":
        print("✅ Система Linux - подходит для облака")
        return True
    else:
        print("⚠️  Локальная система - для тестирования")
        return False

if __name__ == "__main__":
    check_system()
