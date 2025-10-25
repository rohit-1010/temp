from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
from datetime import datetime, timedelta
import jwt
from passlib.context import CryptContext
from bson import ObjectId
import requests
from contextlib import asynccontextmanager

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    client.close()

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()
SECRET_KEY = os.environ.get("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_DAYS = 30

# Create the main app with lifespan handler
app = FastAPI(lifespan=lifespan)
api_router = APIRouter(prefix="/api")

# Logger
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# Models
class UserRegister(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    created_at: datetime

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class Medication(BaseModel):
    id: Optional[str] = None
    user_id: str
    name: str
    dosage: str
    frequency: str  # daily, twice_daily, three_times_daily, weekly
    times: List[str]  # ["09:00", "21:00"]
    start_date: datetime
    end_date: Optional[datetime] = None
    quantity: Optional[int] = None
    refill_reminder_days: int = 7
    instructions: Optional[str] = None
    image: Optional[str] = None  # base64 encoded
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class MedicationCreate(BaseModel):
    name: str
    dosage: str
    frequency: str
    times: List[str]
    start_date: datetime
    end_date: Optional[datetime] = None
    quantity: Optional[int] = None
    refill_reminder_days: int = 7
    instructions: Optional[str] = None
    image: Optional[str] = None

class MedicationIntake(BaseModel):
    id: Optional[str] = None
    user_id: str
    medication_id: str
    medication_name: str
    scheduled_time: datetime
    taken_time: Optional[datetime] = None
    status: str  # taken, skipped, pending
    notes: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

class MedicationIntakeCreate(BaseModel):
    medication_id: str
    scheduled_time: datetime
    status: str
    taken_time: Optional[datetime] = None
    notes: Optional[str] = None

class OCRRequest(BaseModel):
    image: str  # base64 encoded image

class OCRResponse(BaseModel):
    text: str
    parsed_data: dict

# Helper functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Could not validate credentials")
    
    user = await db.users.find_one({"_id": ObjectId(user_id)})
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def parse_medication_text(text: str) -> dict:
    """Simple parser to extract medication info from OCR text"""
    lines = text.split('\n')
    parsed = {
        "name": "",
        "dosage": "",
        "instructions": text
    }
    
    # Try to find medication name (usually first line or contains mg/ml)
    for line in lines:
        line = line.strip()
        if line and not parsed["name"]:
            parsed["name"] = line
            break
    
    # Try to find dosage (contains mg, ml, g, etc.)
    for line in lines:
        if 'mg' in line.lower() or 'ml' in line.lower() or 'g' in line.lower():
            parsed["dosage"] = line.strip()
            break
    
    return parsed

# Auth Routes
@api_router.post("/auth/register", response_model=Token)
async def register(user_data: UserRegister):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user_dict = {
        "email": user_data.email,
        "password": get_password_hash(user_data.password),
        "name": user_data.name,
        "created_at": datetime.utcnow()
    }
    
    result = await db.users.insert_one(user_dict)
    user_dict["_id"] = result.inserted_id
    
    # Create token
    access_token = create_access_token(data={"sub": str(result.inserted_id)})
    
    user_response = UserResponse(
        id=str(result.inserted_id),
        email=user_dict["email"],
        name=user_dict["name"],
        created_at=user_dict["created_at"]
    )
    
    return Token(access_token=access_token, token_type="bearer", user=user_response)

@api_router.post("/auth/login", response_model=Token)
async def login(user_data: UserLogin):
    user = await db.users.find_one({"email": user_data.email})
    if not user or not verify_password(user_data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    
    access_token = create_access_token(data={"sub": str(user["_id"])})
    
    user_response = UserResponse(
        id=str(user["_id"]),
        email=user["email"],
        name=user["name"],
        created_at=user["created_at"]
    )
    
    return Token(access_token=access_token, token_type="bearer", user=user_response)

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserResponse(
        id=str(current_user["_id"]),
        email=current_user["email"],
        name=current_user["name"],
        created_at=current_user["created_at"]
    )

# Medication Routes
@api_router.post("/medications", response_model=Medication)
async def create_medication(med_data: MedicationCreate, current_user: dict = Depends(get_current_user)):
    med_dict = med_data.dict()
    med_dict["user_id"] = str(current_user["_id"])
    med_dict["created_at"] = datetime.utcnow()
    med_dict["updated_at"] = datetime.utcnow()
    
    result = await db.medications.insert_one(med_dict)
    med_dict["_id"] = result.inserted_id
    med_dict["id"] = str(result.inserted_id)
    
    return Medication(**med_dict)

@api_router.get("/medications", response_model=List[Medication])
async def get_medications(current_user: dict = Depends(get_current_user)):
    medications = await db.medications.find({"user_id": str(current_user["_id"])}).to_list(1000)
    
    result = []
    for med in medications:
        med["id"] = str(med["_id"])
        result.append(Medication(**med))
    
    return result

@api_router.get("/medications/{medication_id}", response_model=Medication)
async def get_medication(medication_id: str, current_user: dict = Depends(get_current_user)):
    try:
        object_id = ObjectId(medication_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid medication ID format")
    
    med = await db.medications.find_one({
        "_id": object_id,
        "user_id": str(current_user["_id"])
    })
    
    if not med:
        raise HTTPException(status_code=404, detail="Medication not found")
    
    med["id"] = str(med["_id"])
    return Medication(**med)

@api_router.put("/medications/{medication_id}", response_model=Medication)
async def update_medication(medication_id: str, med_data: MedicationCreate, current_user: dict = Depends(get_current_user)):
    try:
        object_id = ObjectId(medication_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid medication ID format")
    
    med_dict = med_data.dict()
    med_dict["updated_at"] = datetime.utcnow()
    
    result = await db.medications.update_one(
        {"_id": object_id, "user_id": str(current_user["_id"])},
        {"$set": med_dict}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Medication not found")
    
    updated_med = await db.medications.find_one({"_id": object_id})
    updated_med["id"] = str(updated_med["_id"])
    
    return Medication(**updated_med)

@api_router.delete("/medications/{medication_id}")
async def delete_medication(medication_id: str, current_user: dict = Depends(get_current_user)):
    try:
        object_id = ObjectId(medication_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid medication ID format")
    
    result = await db.medications.delete_one({
        "_id": object_id,
        "user_id": str(current_user["_id"])
    })
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Medication not found")
    
    # Also delete related intake records
    await db.medication_intakes.delete_many({"medication_id": medication_id})
    
    return {"message": "Medication deleted successfully"}

# Medication Intake Routes
@api_router.post("/intakes", response_model=MedicationIntake)
async def create_intake(intake_data: MedicationIntakeCreate, current_user: dict = Depends(get_current_user)):
    # Get medication details
    try:
        med_object_id = ObjectId(intake_data.medication_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid medication ID format")
    
    med = await db.medications.find_one({
        "_id": med_object_id,
        "user_id": str(current_user["_id"])
    })
    
    if not med:
        raise HTTPException(status_code=404, detail="Medication not found")
    
    intake_dict = intake_data.dict()
    intake_dict["user_id"] = str(current_user["_id"])
    intake_dict["medication_name"] = med["name"]
    intake_dict["created_at"] = datetime.utcnow()
    
    result = await db.medication_intakes.insert_one(intake_dict)
    intake_dict["_id"] = result.inserted_id
    intake_dict["id"] = str(result.inserted_id)
    
    return MedicationIntake(**intake_dict)

@api_router.get("/intakes", response_model=List[MedicationIntake])
async def get_intakes(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    medication_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {"user_id": str(current_user["_id"])}
    
    if medication_id:
        query["medication_id"] = medication_id
    
    if start_date:
        query["scheduled_time"] = {"$gte": datetime.fromisoformat(start_date)}
    
    if end_date:
        if "scheduled_time" in query:
            query["scheduled_time"]["$lte"] = datetime.fromisoformat(end_date)
        else:
            query["scheduled_time"] = {"$lte": datetime.fromisoformat(end_date)}
    
    intakes = await db.medication_intakes.find(query).sort("scheduled_time", -1).to_list(1000)
    
    result = []
    for intake in intakes:
        intake["id"] = str(intake["_id"])
        result.append(MedicationIntake(**intake))
    
    return result

@api_router.get("/intakes/today", response_model=List[MedicationIntake])
async def get_today_intakes(current_user: dict = Depends(get_current_user)):
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)
    
    intakes = await db.medication_intakes.find({
        "user_id": str(current_user["_id"]),
        "scheduled_time": {"$gte": today_start, "$lt": today_end}
    }).sort("scheduled_time", 1).to_list(1000)
    
    result = []
    for intake in intakes:
        intake["id"] = str(intake["_id"])
        result.append(MedicationIntake(**intake))
    
    return result

@api_router.put("/intakes/{intake_id}", response_model=MedicationIntake)
async def update_intake(intake_id: str, intake_data: MedicationIntakeCreate, current_user: dict = Depends(get_current_user)):
    try:
        intake_object_id = ObjectId(intake_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid intake ID format")
    
    intake_dict = intake_data.dict()
    
    result = await db.medication_intakes.update_one(
        {"_id": intake_object_id, "user_id": str(current_user["_id"])},
        {"$set": intake_dict}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Intake record not found")
    
    updated_intake = await db.medication_intakes.find_one({"_id": intake_object_id})
    updated_intake["id"] = str(updated_intake["_id"])
    
    return MedicationIntake(**updated_intake)

# OCR Route
@api_router.post("/ocr/process", response_model=OCRResponse)
async def process_ocr(ocr_data: OCRRequest, current_user: dict = Depends(get_current_user)):
    # Note: This is a placeholder. In production, you would use Google ML Kit on the client side
    # or a cloud OCR service here. For now, we'll return a simple response
    text = "Sample Medication Name\n100mg Tablets\nTake one tablet daily with food"
    parsed = parse_medication_text(text)
    
    return OCRResponse(text=text, parsed_data=parsed)

# Stats Route
@api_router.get("/stats/adherence")
async def get_adherence_stats(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {"user_id": str(current_user["_id"])}
    
    if start_date:
        query["scheduled_time"] = {"$gte": datetime.fromisoformat(start_date)}
    if end_date:
        if "scheduled_time" in query:
            query["scheduled_time"]["$lte"] = datetime.fromisoformat(end_date)
        else:
            query["scheduled_time"] = {"$lte": datetime.fromisoformat(end_date)}
    
    all_intakes = await db.medication_intakes.find(query).to_list(10000)
    
    total = len(all_intakes)
    taken = len([i for i in all_intakes if i["status"] == "taken"])
    skipped = len([i for i in all_intakes if i["status"] == "skipped"])
    pending = len([i for i in all_intakes if i["status"] == "pending"])
    
    adherence_rate = (taken / total * 100) if total > 0 else 0
    
    return {
        "total": total,
        "taken": taken,
        "skipped": skipped,
        "pending": pending,
        "adherence_rate": round(adherence_rate, 2)
    }

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
