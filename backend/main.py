from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def home():
    return{"message": "NFL Stats API is running"}