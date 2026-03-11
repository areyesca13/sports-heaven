import pandas as pd
from datetime import datetime

url = "https://www.espn.com/nfl/stats/player"

tables = pd.read_html(url)

players = tables[0]
stats = tables[1]
df = pd.concat([players, stats], axis=1)


# add timestamp column so we know when data was scraped
df["last_updated"] = datetime.now()

df.to_csv("../data/qb_stats.csv", index=False)
print("dataset updated")