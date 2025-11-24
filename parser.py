from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import time
import re
import os
from database import save_draw, get_draws_count, get_moscow_time

class SimpleParser:
    def __init__(self):
        self.setup_driver()
        
    def setup_driver(self):
        chrome_options = Options()
        
        # Настройки для облака
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        
        # Для Heroku
        chrome_options.binary_location = os.environ.get("GOOGLE_CHROME_BIN", "")
        chrome_options.add_argument("--disable-dev-shm-usage")
        
        self.driver = webdriver.Chrome(
            executable_path=os.environ.get("CHROMEDRIVER_PATH", "chromedriver"),
            options=chrome_options
        )
        
    def update_database(self):
        print(f"🔄 Начинаем парсинг: {get_moscow_time().strftime('%H:%M:%S')}")
        
        try:
            url = "https://www.lotonews.ru/draws/archive/rapido2"
            self.driver.get(url)
            time.sleep(8)
            
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            tables = soup.find_all('table')
            
            saved_count = 0
            for table in tables:
                rows = table.find_all('tr')
                
                for row in rows[2:12]:  # Берем 10 тиражей
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 3:
                        draw_data = self.parse_row(cells)
                        if draw_data and save_draw(draw_data):
                            saved_count += 1
                            print(f"✅ Сохранен тираж №{draw_data['draw_number']}")
            
            total = get_draws_count()
            print(f"🎉 Готово! Сохранено: {saved_count}, Всего: {total}")
            return saved_count
            
        except Exception as e:
            print(f"❌ Ошибка: {e}")
            return 0
     
    def parse_row(self, cells):
        try:
            # Дата
            date_text = cells[0].get_text(strip=True)
            
            # Номер тиража
            draw_number_text = cells[1].get_text(strip=True)
            draw_number_match = re.search(r'№?\s*(\d+)', draw_number_text)
            if not draw_number_match:
                return None
            draw_number = int(draw_number_match.group(1))
            
            # Числа
            numbers_text = cells[2].get_text()
            numbers = re.findall(r'\b([1-9]|1[0-9]|20|[1-4])\b', numbers_text)
            numbers = [int(num) for num in numbers]
            
            # Разделяем
            main_numbers = [num for num in numbers if 1 <= num <= 20][:8]
            additional_numbers = [num for num in numbers if 1 <= num <= 4]
            
            if len(main_numbers) == 8 and additional_numbers:
                main_numbers.sort()
                return {
                    'draw_number': draw_number,
                    'draw_date': date_text,
                    'ball1': main_numbers[0], 'ball2': main_numbers[1], 'ball3': main_numbers[2],
                    'ball4': main_numbers[3], 'ball5': main_numbers[4], 'ball6': main_numbers[5],
                    'ball7': main_numbers[6], 'ball8': main_numbers[7],
                    'additional_ball': additional_numbers[-1],
                    'numbers': ', '.join(map(str, main_numbers)),
                    'additional_number': additional_numbers[-1]
                }
            
        except Exception as e:
            pass
            
        return None
     
    def close(self):
        self.driver.quit()

def main():
    parser = SimpleParser()
    try:
        parser.update_database()
    finally:
        parser.close()

if __name__ == "__main__":
    main()
