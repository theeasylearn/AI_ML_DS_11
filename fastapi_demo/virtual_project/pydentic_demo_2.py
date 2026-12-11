from pydantic import BaseModel, Field, ValidationError, field_validator, ConfigDict,model_validator

class Employee(BaseModel):
    model_config = ConfigDict(validate_assignment=True)

    skills: list[str] = Field(default_factory=list, max_length=20)
    age: int = Field(ge=18, le=70)
    years_of_experience: float = Field(ge=0, le=50)
    
    # below function will run automatically when ever we set value for skills
    @field_validator("skills")
    @classmethod
    def unique_skill(cls, skills: list[str]):
        print("unique skill function executed.")

        # Create empty set
        un_skills = set()

        for item in skills:
            item = item.strip().lower()
            un_skills.add(item)

        return list(un_skills)
    
    @model_validator(mode="after") # runs AFTER all fields are validated
    def experience_must_fit_age(self) -> "EmployeeSalaryInput":
        if self.years_of_experience > self.age - 16:
            raise ValueError("years_of_experience is too high for the given age")
        return self
try:
    e1 = Employee(age=30,years_of_experience=25)
    e1.skills = ['python', 'mysql', 'ML', 'DSA', 'api', 'Python', 'ml','python']

    print("Object dump", e1.model_dump())
    print("Object JSON dump", e1.model_dump_json())

except ValidationError as error:
    print(error)