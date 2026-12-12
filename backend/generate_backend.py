from pathlib import Path

ROOT = Path(__file__).parent
FILES = {}

FILES["app/core/config.py"] = r'''
import os
from dotenv import load_dotenv

load_dotenv()

APP_NAME = os.getenv("APP_NAME", "Business Intelligence Copilot")
DATABASE_URL = os.getenv("DATABASE_URL")
SECRET_KEY = os.getenv("SECRET_KEY", "change-this-secret-key")
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 30
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "uploads"))
MAX_UPLOAD_SIZE = int(os.getenv("MAX_UPLOAD_SIZE", 10485760))
'''

FILES["app/core/database.py"] = r'''
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from app.core.config import DATABASE_URL

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL missing. Configure backend/.env")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
'''

FILES["app/core/security.py"] = r'''
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from app.core.config import SECRET_KEY, ALGORITHM, TOKEN_EXPIRE_MINUTES

def hash_password(password: str):
    salt = secrets.token_bytes(16)
    key = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310000)
    return salt.hex() + "$" + key.hex()

def verify_password(password: str, stored: str):
    try:
        salt, expected = stored.split("$")
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(salt), 310000
        )
        return hmac.compare_digest(actual.hex(), expected)
    except Exception:
        return False

def create_token(user_id: int):
    expire = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_EXPIRE_MINUTES)
    return jwt.encode(
        {"sub": str(user_id), "exp": expire},
        SECRET_KEY,
        algorithm=ALGORITHM
    )

def decode_token(token: str):
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None
'''

FILES["app/models/user.py"] = r'''
from sqlalchemy import String, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
'''

FILES["app/models/dataset.py"] = r'''
from sqlalchemy import String, ForeignKey, Integer, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class Dataset(Base):
    __tablename__ = "datasets"

    id: Mapped[int] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(String(255))
    file_path: Mapped[str] = mapped_column(String(500))
    rows: Mapped[int] = mapped_column(Integer, default=0)
    columns: Mapped[int] = mapped_column(Integer, default=0)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
'''

FILES["app/models/__init__.py"] = r'''
from app.models.user import User
from app.models.dataset import Dataset
'''

FILES["app/api/dependencies.py"] = r'''
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import decode_token
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    payload = decode_token(token)
    if not payload or not payload.get("sub"):
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.get(User, int(payload["sub"]))
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    return user
'''

FILES["app/api/auth.py"] = r'''
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, Field
from app.core.database import get_db
from app.core.security import hash_password, verify_password, create_token
from app.models.user import User
from app.api.dependencies import get_current_user

router = APIRouter()

class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)

@router.post("/register")
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(409, "Email already registered")
    user = User(
        full_name=data.full_name,
        email=data.email,
        password_hash=hash_password(data.password)
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"id": user.id, "full_name": user.full_name, "email": user.email}

@router.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form.username).first()
    if not user or not verify_password(form.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password")
    return {"access_token": create_token(user.id), "token_type": "bearer"}

@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"id": user.id, "full_name": user.full_name, "email": user.email}
'''

FILES["app/api/datasets.py"] = r'''
from pathlib import Path
import uuid
import pandas as pd
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.config import UPLOAD_DIR, MAX_UPLOAD_SIZE
from app.models.dataset import Dataset
from app.models.user import User
from app.api.dependencies import get_current_user

router = APIRouter()

def get_owned_dataset(dataset_id, user, db):
    dataset = db.get(Dataset, dataset_id)
    if not dataset or dataset.owner_id != user.id:
        raise HTTPException(404, "Dataset not found")
    return dataset

def read_dataset(path):
    if str(path).lower().endswith(".csv"):
        return pd.read_csv(path)
    return pd.read_excel(path)

@router.post("/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    suffix = Path(file.filename).suffix.lower()
    if suffix not in [".csv", ".xlsx"]:
        raise HTTPException(400, "Only CSV and XLSX files are supported")

    content = await file.read()
    if len(content) > MAX_UPLOAD_SIZE:
        raise HTTPException(413, "File exceeds 10 MB limit")
    if not content:
        raise HTTPException(400, "Empty file")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex}{suffix}"
    path = UPLOAD_DIR / safe_name
    path.write_bytes(content)

    try:
        df = read_dataset(path)
    except Exception:
        path.unlink(missing_ok=True)
        raise HTTPException(400, "Could not read dataset")

    dataset = Dataset(
        filename=Path(file.filename).name,
        file_path=str(path),
        rows=len(df),
        columns=len(df.columns),
        owner_id=user.id
    )
    db.add(dataset)
    db.commit()
    db.refresh(dataset)
    return {"id": dataset.id, "filename": dataset.filename,
            "rows": dataset.rows, "columns": dataset.columns}

@router.get("/")
def list_datasets(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(Dataset).filter(Dataset.owner_id == user.id).all()

@router.get("/{dataset_id}/preview")
def preview_dataset(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    dataset = get_owned_dataset(dataset_id, user, db)
    df = read_dataset(dataset.file_path).head(20).fillna("")
    return {"columns": list(df.columns), "data": df.to_dict(orient="records")}

@router.get("/{dataset_id}/statistics")
def dataset_statistics(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    dataset = get_owned_dataset(dataset_id, user, db)
    df = read_dataset(dataset.file_path)
    return {
        "rows": len(df),
        "columns": len(df.columns),
        "missing_values": int(df.isna().sum().sum()),
        "duplicates": int(df.duplicated().sum()),
        "column_types": {str(k): str(v) for k, v in df.dtypes.items()}
    }

@router.delete("/{dataset_id}")
def delete_dataset(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    dataset = get_owned_dataset(dataset_id, user, db)
    Path(dataset.file_path).unlink(missing_ok=True)
    db.delete(dataset)
    db.commit()
    return {"message": "Dataset deleted"}
'''

FILES["app/api/cleaning.py"] = r'''
from pathlib import Path
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.api.dependencies import get_current_user
from app.api.datasets import get_owned_dataset, read_dataset

router = APIRouter()

class CleaningRequest(BaseModel):
    missing_strategy: str = "mean"
    remove_duplicates: bool = True

@router.post("/{dataset_id}")
def clean_dataset(dataset_id: int, options: CleaningRequest,
                  db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    dataset = get_owned_dataset(dataset_id, user, db)
    df = read_dataset(dataset.file_path)
    before = len(df)

    if options.remove_duplicates:
        df = df.drop_duplicates()

    if options.missing_strategy == "drop":
        df = df.dropna()
    elif options.missing_strategy in ("mean", "median", "mode"):
        for col in df.columns:
            if df[col].isna().any():
                if pd.api.types.is_numeric_dtype(df[col]):
                    value = df[col].mean() if options.missing_strategy == "mean" else df[col].median()
                    if options.missing_strategy == "mode":
                        modes = df[col].mode()
                        value = modes.iloc[0] if not modes.empty else 0
                else:
                    modes = df[col].mode()
                    value = modes.iloc[0] if not modes.empty else "Unknown"
                df[col] = df[col].fillna(value)
    else:
        raise HTTPException(400, "Strategy must be mean, median, mode or drop")

    output = Path(dataset.file_path).with_name(
        Path(dataset.file_path).stem + "_cleaned.csv"
    )
    df.to_csv(output, index=False)
    return {
        "message": "Cleaning completed",
        "original_rows": before,
        "cleaned_rows": len(df),
        "removed_rows": before - len(df),
        "cleaned_file": str(output)
    }
'''

FILES["app/api/analytics.py"] = r'''
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.api.dependencies import get_current_user
from app.api.datasets import get_owned_dataset, read_dataset

router = APIRouter()

@router.get("/{dataset_id}/summary")
def summary(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    dataset = get_owned_dataset(dataset_id, user, db)
    df = read_dataset(dataset.file_path)
    return {
        "shape": {"rows": len(df), "columns": len(df.columns)},
        "numeric_summary": df.describe().replace({float("nan"): None}).to_dict(),
        "missing_values": df.isna().sum().to_dict()
    }

@router.get("/{dataset_id}/correlation")
def correlation(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    dataset = get_owned_dataset(dataset_id, user, db)
    df = read_dataset(dataset.file_path)
    numeric = df.select_dtypes(include="number")
    return {"columns": list(numeric.columns),
            "correlation": numeric.corr().fillna(0).to_dict()}
'''

FILES["app/api/ai.py"] = r'''
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.core.config import GEMINI_API_KEY
from app.models.user import User
from app.api.dependencies import get_current_user

router = APIRouter()

class AIRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)

@router.post("/ask")
def ask_ai(data: AIRequest, user: User = Depends(get_current_user)):
    if not GEMINI_API_KEY:
        raise HTTPException(503, "Gemini API key is not configured. Add GEMINI_API_KEY to backend/.env")
    try:
        from google import genai
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=data.question
        )
        return {"answer": response.text, "provider": "Google Gemini"}
    except Exception as exc:
        raise HTTPException(502, f"Gemini request failed: {str(exc)}")
'''

FILES["app/api/dashboard.py"] = r'''
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.database import get_db
from app.models.user import User
from app.models.dataset import Dataset
from app.api.dependencies import get_current_user

router = APIRouter()

@router.get("/overview")
def overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    datasets = db.query(Dataset).filter(Dataset.owner_id == user.id).all()
    return {
        "total_datasets": len(datasets),
        "total_rows": sum(d.rows for d in datasets),
        "total_columns": sum(d.columns for d in datasets),
        "recent_datasets": [
            {"id": d.id, "filename": d.filename, "rows": d.rows, "columns": d.columns}
            for d in datasets[-5:]
        ]
    }
'''

FILES["app/api/exports.py"] = r'''
from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pathlib import Path
from app.core.database import get_db
from app.models.user import User
from app.api.dependencies import get_current_user
from app.api.datasets import get_owned_dataset, read_dataset

router = APIRouter()

@router.get("/{dataset_id}/csv")
def export_csv(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    dataset = get_owned_dataset(dataset_id, user, db)
    df = read_dataset(dataset.file_path)
    output = Path(dataset.file_path).with_name(f"export_{dataset.id}.csv")
    df.to_csv(output, index=False)
    return FileResponse(output, filename=f"{Path(dataset.filename).stem}_export.csv",
                        media_type="text/csv")
'''

FILES["main.py"] = r'''
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.database import Base, engine
from app.models import User, Dataset
from app.api import auth, datasets, cleaning, analytics, ai, dashboard, exports

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Business Intelligence Copilot",
    description="AI-powered data analytics and business intelligence platform",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

prefix = "/api/v1"
app.include_router(auth.router, prefix=f"{prefix}/auth", tags=["Authentication"])
app.include_router(datasets.router, prefix=f"{prefix}/datasets", tags=["Datasets"])
app.include_router(cleaning.router, prefix=f"{prefix}/cleaning", tags=["Data Cleaning"])
app.include_router(analytics.router, prefix=f"{prefix}/analytics", tags=["Analytics"])
app.include_router(ai.router, prefix=f"{prefix}/ai", tags=["AI Intelligence"])
app.include_router(dashboard.router, prefix=f"{prefix}/dashboard", tags=["Dashboard"])
app.include_router(exports.router, prefix=f"{prefix}/exports", tags=["Exports"])

@app.get("/")
def root():
    return {"message": "Business Intelligence Copilot API is running", "docs": "/docs"}

@app.get("/health")
def health():
    return {"status": "healthy"}
'''

FILES["app/api/__init__.py"] = ""
FILES["app/core/__init__.py"] = ""
FILES["app/services/__init__.py"] = ""
FILES["app/analytics/__init__.py"] = ""
FILES["app/ai/__init__.py"] = ""
FILES["app/schemas/__init__.py"] = ""
FILES["app/utils/__init__.py"] = ""

for filename, content in FILES.items():
    path = ROOT / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")
    print("Created:", filename)

print("\nBackend files generated successfully.")