import requests
from bs4 import BeautifulSoup
import pandas as pd 
import time


BASE_URL ="https://www.pro-football-reference.com/"
SCHEDULE_URL ="https://www.pro-football-reference.com/years/2023/games.htm"

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}

session = requests.Session()
session.headers.update(headers)

response = session.get(SCHEDULE_URL)

print(response.status_code)

soup = BeautifulSoup(response.text, "lxml")

print(soup.title)
games=[]

table = soup.select_one("#games")

if table is None:
    print("Games table not found")
    exit()

for row in table.find_all("tr"):

    boxscore = row.find("td", {"data-stat": "boxscore_word"})

    if boxscore and boxscore.find("a"):

        link = boxscore.find("a")["href"]
        games.append(BASE_URL + link)