import requests
from bs4 import BeautifulSoup
import os

URL = os.getenv("KRISHA_URL", "https://krisha.kz/arenda/kvartiry/almaty-bostandykskij/?das[live.rooms][]=1&das[price][to]=300000")

HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}
def get_data():
    try:
        response = requests.get(URL, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(response.txt, 'html.parser')
        ads_list = []
        for card in soup.select('.a-card'):
            title_tag = card.select_one('.a-card__title')
            if not title_tag: continue
            ads_list.append({"title": title_tag.text.strip()})
        return ads_list
        print(f"Статус ответа: {response.status_code}")
    except Exception as e:
        print(f"Ошибка: {e}")

if __name__ == "main":
    data = get_data()
    for item in data:
        print(item)