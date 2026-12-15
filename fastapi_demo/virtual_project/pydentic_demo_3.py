# main.py
# Module 4: Request Body and Pydantic (All endpoints use POST)

from datetime import date, datetime
from typing import Annotated, Literal
from fastapi import FastAPI, Form, HTTPException
from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

app = FastAPI(
    title="Module 4 Request Body and Pydantic",
    description="Student registration, loan application, salary and house price validation via POST.",
    version="1.0.0",
)


# ==========================================
# Example 1: Student Registration API (POST)
# ==========================================
class Address(BaseModel):
    city: str
    state: str = Field(default="Gujarat", max_length=50)
    pincode: str = Field(pattern=r"^\d{6}$", description="6-digit Indian PIN code")


class StudentRegistrationBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(min_length=2, max_length=100, pattern=r"^[A-Za-z .]+$")
    email: EmailStr
    mobile_number: str = Field(pattern=r"^[6-9]\d{9}$", description="10-digit Indian mobile")
    date_of_birth: date
    course: Literal["Python", "Data Science", "Machine Learning", "FastAPI"]
    password: str = Field(min_length=8, max_length=64)
    referral_code: str | None = None

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, full_name: str) -> str:
        return " ".join(full_name.split()).title()

    @field_validator("date_of_birth")
    @classmethod
    def check_minimum_age(cls, date_of_birth: date) -> date:
        today = date.today()
        age = today.year - date_of_birth.year - (
            (today.month, today.day) < (date_of_birth.month, date_of_birth.day)
        )
        if age < 15:
            raise ValueError("Student must be at least 15 years old")
        return date_of_birth


class StudentRegistration(StudentRegistrationBase):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "full_name": "kavya desai",
                    "email": "kavya.desai@example.com",
                    "mobile_number": "9876543210",
                    "date_of_birth": "2004-08-15",
                    "course": "Machine Learning",
                    "address": {"city": "Bhavnagar", "pincode": "364001"},
                    "password": "Secure@123",
                }
            ]
        },
    )

    address: Address


class StudentRegistrationForm(Address, StudentRegistrationBase):
    """Flat form model so Swagger UI renders textboxes and dropdowns instead of nested JSON."""

    def to_registration(self) -> StudentRegistration:
        data = self.model_dump()
        address = Address(
            city=data.pop("city"),
            state=data.pop("state"),
            pincode=data.pop("pincode"),
        )
        return StudentRegistration(**data, address=address)


class StudentRegistrationResponse(BaseModel):
    student_id: int
    full_name: str
    email: EmailStr
    course: str
    address: Address
    registered_at: datetime


registered_students: dict[int, dict] = {}


@app.post("/students/register", response_model=StudentRegistrationResponse, status_code=201)
def register_student(registration_form: Annotated[StudentRegistrationForm, Form()]):
    registration = registration_form.to_registration()
    for existing_student in registered_students.values():
        if existing_student["email"] == registration.email:
            raise HTTPException(status_code=409, detail="Email is already registered")

    new_student_id = len(registered_students) + 1
    student_record = {
        "student_id": new_student_id,
        **registration.model_dump(),
        "registered_at": datetime.now(),
    }
    registered_students[new_student_id] = student_record
    return student_record


# ==========================================
# Example 2: Loan Application API (POST)
# ==========================================
class LoanApplication(BaseModel):
    model_config = ConfigDict(extra="forbid")

    applicant_name: str = Field(min_length=2, max_length=100)
    applicant_age: int = Field(ge=21, le=65)
    employment_type: Literal["salaried", "self_employed", "unemployed"]
    employer_name: str | None = Field(default=None, max_length=100)
    monthly_income_inr: float = Field(gt=0)
    coapplicant_monthly_income_inr: float = Field(default=0, ge=0)
    loan_amount_inr: float = Field(ge=10_000, le=10_000_000)
    loan_term_months: int = Field(ge=6, le=360)
    existing_monthly_emi_inr: float = Field(default=0, ge=0)
    has_credit_history: bool
    loan_purpose: Literal["home", "education", "vehicle", "personal", "business"]

    @model_validator(mode="after")
    def check_cross_field_rules(self) -> "LoanApplication":
        if self.employment_type == "salaried" and not self.employer_name:
            raise ValueError("employer_name is required for salaried applicants")

        age_at_loan_end = self.applicant_age + self.loan_term_months / 12
        if age_at_loan_end > 70:
            raise ValueError(
                f"Loan would end at age {age_at_loan_end:.0f}; it must end by age 70"
            )
        return self


class LoanApplicationSummary(BaseModel):
    application_id: int
    applicant_name: str
    total_monthly_income_inr: float
    estimated_monthly_emi_inr: float
    emi_to_income_ratio_percent: float
    status: str
    note: str


ASSUMED_ANNUAL_INTEREST_RATE = 10.0


def calculate_emi(principal: float, annual_rate_percent: float, months: int) -> float:
    monthly_rate = annual_rate_percent / 12 / 100
    growth_factor = (1 + monthly_rate) ** months
    return principal * monthly_rate * growth_factor / (growth_factor - 1)


loan_applications: dict[int, dict] = {}


@app.post("/loans/apply", response_model=LoanApplicationSummary, status_code=201)
def apply_for_loan(application: Annotated[LoanApplication, Form()]):
    total_income = (
        application.monthly_income_inr + application.coapplicant_monthly_income_inr
    )
    new_emi = calculate_emi(
        application.loan_amount_inr,
        ASSUMED_ANNUAL_INTEREST_RATE,
        application.loan_term_months,
    )
    total_monthly_obligation = new_emi + application.existing_monthly_emi_inr
    emi_ratio_percent = (total_monthly_obligation / total_income) * 100

    application_id = len(loan_applications) + 1
    loan_applications[application_id] = application.model_dump()

    return LoanApplicationSummary(
        application_id=application_id,
        applicant_name=application.applicant_name,
        total_monthly_income_inr=round(total_income, 2),
        estimated_monthly_emi_inr=round(new_emi, 2),
        emi_to_income_ratio_percent=round(emi_ratio_percent, 2),
        status="received",
        note="Input validated only. This is not a lending decision.",
    )


# ==========================================
# Example 3: Employee Salary Prediction (POST)
# ==========================================
class EmployeeSalaryInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    age: int = Field(ge=18, le=70)
    years_of_experience: float = Field(ge=0, le=50)
    education_level: Literal["high_school", "bachelors", "masters", "phd"]
    job_role: Literal["data_analyst", "data_scientist", "ml_engineer", "software_developer"]
    city_tier: Literal[1, 2, 3] = Field(description="1 = metro, 2 = large city, 3 = small city")
    skills: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("city_tier", mode="before")
    @classmethod
    def parse_city_tier(cls, value: int | str) -> int | str:
        # HTML forms submit all values as strings; convert numeric string before Literal[1, 2, 3] check.
        if isinstance(value, str) and value.isdigit():
            return int(value)
        return value

    @field_validator("skills")
    @classmethod
    def normalize_skills(cls, skills: list[str]) -> list[str]:
        cleaned_skills = []
        for skill in skills:
            skill = skill.strip().lower()
            if skill and skill not in cleaned_skills:
                cleaned_skills.append(skill)
        return cleaned_skills

    @model_validator(mode="after")
    def experience_must_fit_age(self) -> "EmployeeSalaryInput":
        if self.years_of_experience > self.age - 16:
            raise ValueError("years_of_experience is too high for the given age")
        return self


class SalaryInputValidationResult(BaseModel):
    is_valid: bool
    cleaned_input: EmployeeSalaryInput
    skill_count: int
    message: str


@app.post("/validate/salary-input", response_model=SalaryInputValidationResult)
def validate_salary_input(employee: Annotated[EmployeeSalaryInput, Form()]):
    return SalaryInputValidationResult(
        is_valid=True,
        cleaned_input=employee,
        skill_count=len(employee.skills),
        message="Input is valid and ready for the salary model",
    )


# ==========================================
# Example 4: House Price Prediction (POST)
# ==========================================
class HouseFeatures(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "area_sqft": 1200,
                    "bedrooms": 2,
                    "bathrooms": 2,
                    "property_age_years": 5,
                }
            ]
        },
    )

    area_sqft: float = Field(gt=200, le=20000, description="Built-up area in square feet")
    bedrooms: int = Field(ge=1, le=10)
    bathrooms: int = Field(ge=1, le=10)
    property_age_years: int = Field(ge=0, le=100)

    @model_validator(mode="after")
    def check_room_consistency(self) -> "HouseFeatures":
        if self.bathrooms > self.bedrooms + 2:
            raise ValueError("Too many bathrooms compared to bedrooms")
        if self.area_sqft / self.bedrooms < 100:
            raise ValueError("Area is too small for the number of bedrooms")
        return self


FEATURE_ORDER = ["area_sqft", "bedrooms", "bathrooms", "property_age_years"]


class HousePricePrediction(BaseModel):
    input_features: HouseFeatures
    feature_vector: list[float]
    predicted_price_inr: float
    note: str


class HouseBatchRequest(BaseModel):
    houses: list[HouseFeatures] = Field(min_length=1, max_length=100)


class HouseBatchResponse(BaseModel):
    total_houses: int
    predictions: list[HousePricePrediction]


def placeholder_price_formula(feature_vector: list[float]) -> float:
    area, bedrooms, bathrooms, age = feature_vector
    price = (3000 * area) + (200_000 * bedrooms) + (150_000 * bathrooms) - (25_000 * age)
    return max(price, 500_000)


def build_house_prediction(house: HouseFeatures) -> HousePricePrediction:
    house_as_dict = house.model_dump()
    feature_vector = [float(house_as_dict[name]) for name in FEATURE_ORDER]
    return HousePricePrediction(
        input_features=house,
        feature_vector=feature_vector,
        predicted_price_inr=round(placeholder_price_formula(feature_vector), 2),
        note="Placeholder formula. A trained model replaces this in Module 6.",
    )


@app.post("/predict/house-price", response_model=HousePricePrediction)
def predict_house_price(house: Annotated[HouseFeatures, Form()]):
    return build_house_prediction(house)


@app.post("/predict/house-price/batch", response_model=HouseBatchResponse)
def predict_house_price_batch(batch_request: HouseBatchRequest):
    predictions = [build_house_prediction(house) for house in batch_request.houses]
    return HouseBatchResponse(total_houses=len(predictions), predictions=predictions)

### POST Endpoints Summary
# * `POST /students/register` — expects `StudentRegistration` JSON body[cite: 38]
# * `POST /loans/apply` — expects `LoanApplication` JSON body[cite: 39, 40]
# * `POST /validate/salary-input` — expects `EmployeeSalaryInput` JSON body[cite: 40]
# * `POST /predict/house-price` — expects `HouseFeatures` JSON body[cite: 41, 42]
# * `POST /predict/house-price/batch` — expects `HouseBatchRequest` JSON body[cite: 41, 42]