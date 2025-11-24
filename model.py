import pandas as pd
import numpy as np
import sqlite3
from collections import defaultdict
import random
from database import get_moscow_time

class SimpleModel:
    def __init__(self):
        self.main_number_freq = defaultdict(int)
        self.add_number_freq = defaultdict(int)
        self.is_trained = False
        self.hot_numbers = []
        self.cold_numbers = []
        
    def train(self):
        print(f"🧠 Обучаем модель: {get_moscow_time().strftime('%H:%M:%S')}")
        
        conn = sqlite3.connect('rapido.db')
        query = "SELECT * FROM draws ORDER BY draw_number ASC"
        df = pd.read_sql_query(query, conn)
        conn.close()
        
        if df.empty:
            print("❌ Нет данных для обучения")
            return False
            
        # Собираем статистику
        all_main_numbers = []
        
        for _, draw in df.iterrows():
            main_numbers = [
                draw['ball1'], draw['ball2'], draw['ball3'], draw['ball4'],
                draw['ball5'], draw['ball6'], draw['ball7'], draw['ball8']
            ]
            
            for num in main_numbers:
                self.main_number_freq[num] += 1
                all_main_numbers.append(num)
            
            add_num = draw['additional_number']
            self.add_number_freq[add_num] += 1
        
        # Находим горячие и холодные числа
        total_draws = len(all_main_numbers) / 8
        expected_freq = total_draws * (8/20)
        
        for num in range(1, 21):
            actual_freq = self.main_number_freq[num]
            if actual_freq > expected_freq * 1.2:
                self.hot_numbers.append(num)
            elif actual_freq < expected_freq * 0.8:
                self.cold_numbers.append(num)
        
        self.is_trained = True
        print(f"✅ Модель обучена! Горячих: {len(self.hot_numbers)}, Холодных: {len(self.cold_numbers)}")
        return True
        
    def generate_predictions(self, num_predictions=10):
        if not self.is_trained:
            return []
            
        predictions = []
        
        for i in range(num_predictions):
            # Берем 5 горячих чисел и 3 случайных
            hot_count = min(5, len(self.hot_numbers))
            random_count = 8 - hot_count
            
            hot_nums = random.sample(self.hot_numbers, hot_count) if self.hot_numbers else []
            
            # Случайные числа (избегаем холодных)
            available_nums = [n for n in range(1, 21) if n not in hot_nums and n not in self.cold_numbers]
            if len(available_nums) < random_count:
                available_nums = [n for n in range(1, 21) if n not in hot_nums]
            
            random_nums = random.sample(available_nums, min(random_count, len(available_nums)))
            
            main_numbers = sorted(hot_nums + random_nums)
            
            # Дополнительное число
            if self.add_number_freq:
                add_number = max(self.add_number_freq.items(), key=lambda x: x[1])[0]
            else:
                add_number = random.randint(1, 4)
            
            # Уверенность
            hot_ratio = len(hot_nums) / 8
            confidence = round(hot_ratio * 100, 1)
            
            predictions.append({
                'id': i + 1,
                'main_numbers': main_numbers,
                'add_number': add_number,
                'confidence': confidence,
                'hot_count': len(hot_nums)
            })
        
        # Сортируем по уверенности
        predictions.sort(key=lambda x: x['confidence'], reverse=True)
        return predictions

# Глобальная модель
rapido_model = SimpleModel()
