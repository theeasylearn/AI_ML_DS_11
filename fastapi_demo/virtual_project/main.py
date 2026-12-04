from fastapi import FastAPI 
from datetime import datetime
app = FastAPI()

#define route 
@app.get("/date")
def getDate():
    today = datetime.now()
    return {"day":today.day,"month":today.month,"year":today.year,"developer":'ankit'}


@app.get("/time")
def getTime():
    today = datetime.now()
    return {"hour":today.hour,"minutes":today.minute,"seconds":today.second}

