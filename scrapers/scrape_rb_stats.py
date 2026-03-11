import pandas as pd
from datetime import datetime

url = "https://www.espn.com/nfl/stats/player/_/stat/rushing"

tables = pd.read_html(url)

players = tables[0]
stats = tables[1]
df = pd.concat([players, stats], axis=1)
rb_df = df[df["POS"]=="RB"]

rb_df = rb_df.reset_index(drop=True)
# add timestamp column so we know when data was scraped
rb_df["last_updated"] = datetime.now()

df.to_csv("../data/rb_stats.csv", index=False)
print("dataset updated")