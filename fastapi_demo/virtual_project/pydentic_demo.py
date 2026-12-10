from pydantic import BaseModel, Field, ValidationError

class InterestFeature(BaseModel):
    amount : int = Field(ge=1,le=10000000)
    rate : float = Field(ge=0,le=18)
    year : int = Field(ge=1,le=20)

try:
    #create valid object 
    I1 = InterestFeature(amount=100000,rate=10.5,year=2)
    print("Object dump ",I1.model_dump())
    print("Object JSON dump ",I1.model_dump_json())

    I2 = InterestFeature(amount=100000000,rate=30.5,year=200)
    print("Object dump ",I2.model_dump())
    print("Object JSON dump ",I2.model_dump_json())

except ValidationError as error:
    print(error)