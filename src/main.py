import requests
from bs4 import BeautifulSoup
from datetime import datetime
import os
import sys
sys.stdout.reconfigure(line_buffering=True)
print("DEBUG: СКРИПТ ЗАПУЩЕН И РАБОТАЕТ", file=sys.stdout, flush=True)
import time
import psycopg2
# Добавь эти строки сразу после всех импортов
#os.chdir(os.path.dirname(sys.executable))

# URL аренды с фильтрами
URL = "https://krisha.kz/arenda/kvartiry/almaty-bostandykskij/?das[live.rooms][]=1&das[live.rooms][]=2&das[price][to]=300000"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def generate_html(ads):
    """Генерирует HTML-отчет и сохраняет его в примонтированную директорию /data."""
    
    # Жестко заданный путь, который должен соответствовать volumeMounts в deployment.yaml
    output_dir = "/data"
    file_path = os.path.join(output_dir, "rent_report.html")
    
    try:
        # Проверяем, существует ли папка, если нет — создаем (на случай тестов без PVC)
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(f"""
            <html>
            <head>
                <meta charset="utf-8">
                <title>Квартиры Крыша</title>
                <style>
                    body {{ font-family: sans-serif; margin: 20px; }}
                    .ad {{ border-bottom: 1px solid #ccc; padding: 10px 0; }}
                    .price {{ font-weight: bold; color: #d32f2f; }}
                </style>
            </head>
            <body>
                <h1>Квартиры по району (обновлено: {datetime.now().strftime("%H:%M")})</h1>
                {"".join([f'''
                <div class="ad">
                    <a href="{ad['link']}" target="_blank">{ad.get('title', 'Без названия')}</a><br>
                    <span class="price">{ad.get('price', '0')} ₸</span> - {ad.get('address', 'Без адреса')}
                </div>''' for ad in ads])}
            </body>
            </html>
            """)
        print(f"Отчет успешно сохранен: {file_path}")
    except Exception as e:
        print(f"Критическая ошибка при записи файла: {e}")

def get_data():
    try:
        response = requests.get(URL, headers=HEADERS)
        soup = BeautifulSoup(response.text, 'html.parser')
        ads_list = []
        
        for card in soup.select('.a-card'):
            title_tag = card.select_one('.a-card__title')
            if not title_tag: continue
            
            price_tag = card.select_one('.a-card__price')
            price = price_tag.text.strip().replace('\xa0', ' ').replace(' ', '').replace('₸', '').replace('замесяц', '') if price_tag else "0"
            
            ads_list.append({
                "link": "https://krisha.kz" + title_tag['href'],
                "title": title_tag.text.strip(),
                "price": price,
                "address": card.select_one('.a-card__subtitle').text.strip() if card.select_one('.a-card__subtitle') else ""
                #"subtitle": card.select_one('.a-card__subtitle').text.strip() if card.select_one('.a-card__subtitle') else ""
            })
        return ads_list
    except Exception as e:
        print(f"Ошибка: {e}")
        return []
    
def save_to_db(ads):
    print(f"DEBUG: Старт функции save_to_db. Объявлений к записи: {len(ads)}", flush=True)
    
    if not ads:
        return

    try:
        conn = psycopg2.connect(
            host="postgres-service",
            database="postgres",
            user="postgres",
            password="mysecretpassword"
        )
        cur = conn.cursor()
        
        # 1. Получаем все колонки кроме id
        cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name = 'ads' AND column_name != 'id'")
        all_columns = [row[0] for row in cur.fetchall()]
        
        # 2. Разделяем колонки для данных и для времени
        data_columns = [c for c in all_columns if c != 'created_at']
        
        # 3. Формируем запрос
        # Вставляем CURRENT_TIMESTAMP прямо в SQL, чтобы не передавать лишний аргумент из Python
        cols_str = ", ".join(data_columns + ['created_at'])
        placeholders = ", ".join(["%s"] * len(data_columns) + ['CURRENT_TIMESTAMP'])
        
        # Обновляем все, кроме 'link' и 'created_at'
        update_str = ", ".join([f"{c} = EXCLUDED.{c}" for c in data_columns if c != 'link'])
        
        query = f"""
            INSERT INTO ads ({cols_str}) 
            VALUES ({placeholders}) 
            ON CONFLICT (link) 
            DO UPDATE SET 
                {update_str}, 
                created_at = CURRENT_TIMESTAMP
        """
        
        # 4. Вставка данных
        for ad in ads:
            # Берем только те значения, которые соответствуют data_columns
            values = [ad.get(c) for c in data_columns]
            try:
                cur.execute(query, values)
            except Exception as inner_e:
                print(f"DEBUG: ОШИБКА при вставке {ad.get('link')}: {inner_e}")
                raise
        
        conn.commit()
        cur.close()
        conn.close()
        print(f"Успешно обработано {len(ads)} объявлений.")
        
    except Exception as e:
        print(f"Ошибка при работе с БД: {e}")

if __name__ == "__main__":
    # Определяем путь к папке вывода
    output_dir = "/app/output"
    
    # Если мы не в K8s (тестируем локально), используем текущую папку
    if not os.path.exists(output_dir):
        output_dir = "."
        
    print(f"Парсинг запущен. Сохраняю в {output_dir}")
    
    while True:
        data = get_data()
        if data:
            generate_html(data) # Убедись, что внутри generate_html путь использует output_dir!
            save_to_db(data)
        else:
            print("Ничего не нашел.")
        
        print("Сплю 30 минут...")
        time.sleep(1800)
