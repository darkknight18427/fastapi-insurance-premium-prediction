
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, computed_field, field_validator
from typing import Literal, Annotated
from pathlib import Path
import pandas as pd
import pickle
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "model.pkl"
STATIC_DIR = BASE_DIR / "static"
TEMPLATE_DIR = BASE_DIR / "templates"


# Load ML model
try:
    with open(MODEL_PATH, "rb") as f:
        model = pickle.load(f)

    logger.info("ML model loaded successfully.")

except FileNotFoundError:
    raise RuntimeError(f"Model file not found: {MODEL_PATH}")

except Exception as e:
    raise RuntimeError(f"Could not load ML model: {e}")


# Initialize FastAPI
app = FastAPI(
    title="Bangladesh Insurance Premium Prediction API",
    description="An ML-powered insurance premium category prediction API.",
    version="1.1.0"
)


# Static files and templates
app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static"
)

templates = Jinja2Templates(directory=TEMPLATE_DIR)


# Bangladesh city categories
tier_1_cities = [
    "Dhaka",
    "Chattogram"
]

tier_2_cities = [
    "Gazipur",
    "Narayanganj",
    "Sylhet",
    "Rajshahi",
    "Khulna",
    "Cumilla",
    "Rangpur",
    "Mymensingh",
    "Bogura",
    "Cox'S Bazar"
]

tier_3_cities = [
    "Barishal",
    "Jashore",
    "Pabna",
    "Dinajpur",
    "Tangail",
    "Kushtia",
    "Faridpur",
    "Feni",
    "Noakhali",
    "Brahmanbaria",
    "Chandpur",
    "Lakshmipur",
    "Madaripur",
    "Gopalganj",
    "Shariatpur",
    "Jamalpur",
    "Sherpur",
    "Netrokona",
    "Kishoreganj",
    "Habiganj",
    "Moulvibazar",
    "Sunamganj",
    "Thakurgaon",
    "Panchagarh",
    "Nilphamari",
    "Lalmonirhat",
    "Kurigram",
    "Gaibandha",
    "Joypurhat",
    "Naogaon",
    "Natore",
    "Sirajganj",
    "Chapainawabganj",
    "Meherpur",
    "Chuadanga",
    "Jhenaidah",
    "Magura",
    "Narail",
    "Satkhira",
    "Bagerhat",
    "Pirojpur",
    "Jhalokathi",
    "Barguna",
    "Patuakhali",
    "Bhola",
    "Bandarban",
    "Rangamati",
    "Khagrachhari"
]

all_cities = sorted(
    tier_1_cities + tier_2_cities + tier_3_cities
)


# Input validation
class UserInput(BaseModel):

    age: Annotated[int, Field(gt=0, lt=120)]
    weight: Annotated[float, Field(gt=0)]
    height: Annotated[float, Field(gt=0, lt=2.5)]
    income_lpa: Annotated[float, Field(ge=0)]
    smoker: bool
    city: Annotated[str, Field(min_length=1)]

    occupation: Literal[
        "retired",
        "freelancer",
        "student",
        "government_job",
        "business_owner",
        "unemployed",
        "private_job"
    ]

    @field_validator("city")
    @classmethod
    def normalize_city(cls, value):
        value = value.strip().title()

        if not value:
            raise ValueError("City cannot be empty")

        if value not in all_cities:
            raise ValueError("Please select a valid Bangladeshi city.")

        return value

    @computed_field
    @property
    def bmi(self) -> float:
        return self.weight / (self.height ** 2)

    @computed_field
    @property
    def lifestyle_risk(self) -> str:

        if self.smoker and self.bmi > 30:
            return "high"

        elif self.smoker or self.bmi > 27:
            return "medium"

        return "low"

    @computed_field
    @property
    def age_group(self) -> str:

        if self.age < 25:
            return "young"

        elif self.age < 45:
            return "adult"

        elif self.age < 60:
            return "middle_aged"

        return "senior"

    @computed_field
    @property
    def city_tier(self) -> int:

        if self.city in tier_1_cities:
            return 1

        elif self.city in tier_2_cities:
            return 2

        return 3


# Prediction response
class PredictionResponse(BaseModel):
    predicted_category: str
    bmi: float
    age_group: str
    lifestyle_risk: str
    city_tier: int


# Frontend route
@app.get("/")
def home(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={}
    )


# API information
@app.get("/api")
def api_info():

    return {
        "message": "Bangladesh Insurance Premium Prediction API",
        "version": "1.1.0",
        "documentation": "/docs",
        "prediction_endpoint": "/predict",
        "cities_endpoint": "/cities"
    }


# Get available cities for frontend
@app.get("/cities")
def get_cities():

    return {
        "tier_1": tier_1_cities,
        "tier_2": tier_2_cities,
        "tier_3": tier_3_cities,
        "all_cities": all_cities
    }


# Health check
@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "model_loaded": model is not None
    }


# ML prediction endpoint
@app.post("/predict", response_model=PredictionResponse)
def predict_premium(data: UserInput):

    try:

        input_df = pd.DataFrame([{
            "bmi": data.bmi,
            "age_group": data.age_group,
            "lifestyle_risk": data.lifestyle_risk,
            "city_tier": data.city_tier,
            "income_lpa": data.income_lpa,
            "occupation": data.occupation
        }])

        prediction = model.predict(input_df)[0]

        logger.info("Prediction completed successfully.")

        return PredictionResponse(
            predicted_category=str(prediction),
            bmi=round(data.bmi, 2),
            age_group=data.age_group,
            lifestyle_risk=data.lifestyle_risk,
            city_tier=data.city_tier
        )

    except Exception:
        logger.exception("Prediction failed.")

        raise HTTPException(
            status_code=500,
            detail="An error occurred while generating the prediction."
        )
