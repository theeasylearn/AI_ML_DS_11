from enum import Enum
from typing import Annotated
from fastapi import FastAPI, HTTPException, Path, Query
from pydantic import BaseModel

students_db = {
    1: {"student_id": 1, "name": "Aarav", "course": "Python", "city": "Bhavnagar"},
    2: {"student_id": 2, "name": "Diya", "course": "Data Science", "city": "Rajkot"},
    3: {"student_id": 3, "name": "Rohan", "course": "Machine Learning", "city":
    "Ahmedabad"},
    4: {"student_id": 4, "name": "Isha", "course": "Python", "city": "Ahmedabad"},
}
products_db = [
    {"product_id": 1, "name": "Laptop", "category": "electronics", "price_inr": 55000,
    "in_stock": True},
    {"product_id": 2, "name": "Wireless Mouse", "category": "electronics", "price_inr": 799, "in_stock": True},
    {"product_id": 3, "name": "Office Chair", "category": "furniture", "price_inr": 6500, "in_stock": False},
    {"product_id": 4, "name": "Study Table", "category": "furniture", "price_inr": 4200, "in_stock": True},
    {"product_id": 5, "name": "USB Keyboard", "category": "electronics", "price_inr": 650, "in_stock": False},
]

app = FastAPI(
    title='fastAPI example',
    description = "example of api",
    version = 1
)

#define route 
@app.get("/students")
# def getAllStudent(name : str = None): OR
def getAllStudent(name : str | None = None ):
    if name == None:
        return {'total':len(students_db),"data":students_db}
    else:
        temp = []
        for student in students_db.values():
            print(student)
            if student['name'] == name:
                temp.append(student)

        if len(temp) == 0:
            return {'total':0}
        else: 
            return {'total':len(temp),"data":temp}