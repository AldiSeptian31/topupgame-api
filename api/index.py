from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

JWT_SECRET = os.environ.get('JWT_SECRET', 'your-secret-key-change-in-production')
JWT_ALGORITHM = 'HS256'
JWT_EXPIRATION_HOURS = 24 * 30

app = FastAPI()
api_router = APIRouter(prefix="/api")
security = HTTPBearer()

# In-memory storage
GAMES_DATA = [
    {
        'id': 'ml-001',
        'name': 'Mobile Legends',
        'slug': 'mobile-legends',
        'image_url': '/image/MLBB.png',
        'popular': True,
        'active': True
    },
    {
        'id': 'ff-001',
        'name': 'Free Fire',
        'slug': 'free-fire',
        'image_url': '/image/FreeFire.png',
        'popular': True,
        'active': True
    },
    {
        'id': 'pubg-001',
        'name': 'PUBG Mobile',
        'slug': 'pubg-mobile',
        'image_url': '/image/PUBGM.png',
        'popular': True,
        'active': True
    },
    {
        'id': 'gi-001',
        'name': 'Genshin Impact',
        'slug': 'genshin-impact',
        'image_url': '/image/Genshin.png',
        'popular': True,
        'active': True
    },
    {
        'id': 'val-001',
        'name': 'Valorant',
        'slug': 'valorant',
        'image_url': '/image/Valorant.png',
        'popular': False,
        'active': True
    }
]

PACKAGES_DATA = [
    {'id': 'ml-pkg-1', 'game_id': 'ml-001', 'name': '10 Diamonds (10 + 0 Bonus)', 'amount': 10, 'bonus': 0, 'price': 3118},
    {'id': 'ml-pkg-2', 'game_id': 'ml-001', 'name': '50 Diamonds (50 + 5 Bonus)', 'amount': 50, 'bonus': 5, 'price': 15000},
    {'id': 'ml-pkg-3', 'game_id': 'ml-001', 'name': '100 Diamonds (100 + 10 Bonus)', 'amount': 100, 'bonus': 10, 'price': 29500},
    {'id': 'ml-pkg-4', 'game_id': 'ml-001', 'name': '250 Diamonds (250 + 25 Bonus)', 'amount': 250, 'bonus': 25, 'price': 72000},
    {'id': 'ml-pkg-5', 'game_id': 'ml-001', 'name': '500 Diamonds (500 + 50 Bonus)', 'amount': 500, 'bonus': 50, 'price': 142000},
    {'id': 'ml-pkg-6', 'game_id': 'ml-001', 'name': '1000 Diamonds (1000 + 100 Bonus)', 'amount': 1000, 'bonus': 100, 'price': 280000},
    {'id': 'ff-pkg-1', 'game_id': 'ff-001', 'name': '50 Diamonds', 'amount': 50, 'bonus': 0, 'price': 7000},
    {'id': 'ff-pkg-2', 'game_id': 'ff-001', 'name': '100 Diamonds', 'amount': 100, 'bonus': 0, 'price': 14000},
    {'id': 'ff-pkg-3', 'game_id': 'ff-001', 'name': '210 Diamonds', 'amount': 210, 'bonus': 0, 'price': 28000},
    {'id': 'ff-pkg-4', 'game_id': 'ff-001', 'name': '355 Diamonds', 'amount': 355, 'bonus': 0, 'price': 50000},
    {'id': 'ff-pkg-5', 'game_id': 'ff-001', 'name': '720 Diamonds', 'amount': 720, 'bonus': 0, 'price': 100000},
    {'id': 'pubg-pkg-1', 'game_id': 'pubg-001', 'name': '60 UC', 'amount': 60, 'bonus': 0, 'price': 15000},
    {'id': 'pubg-pkg-2', 'game_id': 'pubg-001', 'name': '325 UC', 'amount': 325, 'bonus': 0, 'price': 75000},
    {'id': 'pubg-pkg-3', 'game_id': 'pubg-001', 'name': '660 UC', 'amount': 660, 'bonus': 0, 'price': 150000},
    {'id': 'pubg-pkg-4', 'game_id': 'pubg-001', 'name': '1800 UC', 'amount': 1800, 'bonus': 0, 'price': 400000},
    {'id': 'gi-pkg-1', 'game_id': 'gi-001', 'name': '60 Genesis Crystals', 'amount': 60, 'bonus': 0, 'price': 16000},
    {'id': 'gi-pkg-2', 'game_id': 'gi-001', 'name': '330 Genesis Crystals', 'amount': 330, 'bonus': 0, 'price': 79000},
    {'id': 'gi-pkg-3', 'game_id': 'gi-001', 'name': '1090 Genesis Crystals', 'amount': 1090, 'bonus': 0, 'price': 249000},
    {'id': 'gi-pkg-4', 'game_id': 'gi-001', 'name': '2240 Genesis Crystals', 'amount': 2240, 'bonus': 0, 'price': 499000},
    {'id': 'val-pkg-1', 'game_id': 'val-001', 'name': '420 VP', 'amount': 420, 'bonus': 0, 'price': 45000},
    {'id': 'val-pkg-2', 'game_id': 'val-001', 'name': '700 VP', 'amount': 700, 'bonus': 0, 'price': 75000},
    {'id': 'val-pkg-3', 'game_id': 'val-001', 'name': '1650 VP', 'amount': 1650, 'bonus': 0, 'price': 165000},
    {'id': 'val-pkg-4', 'game_id': 'val-001', 'name': '3650 VP', 'amount': 3650, 'bonus': 0, 'price': 350000}
]

# In-memory user and transaction storage (will reset on restart)
users_db = {}
transactions_db = {}

# Pydantic Models
class UserRegister(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    email: str
    name: str
    created_at: str

class TokenResponse(BaseModel):
    token: str
    user: UserResponse

class Game(BaseModel):
    id: str
    name: str
    slug: str
    image_url: str
    popular: bool
    active: bool

class Package(BaseModel):
    id: str
    game_id: str
    name: str
    amount: int
    bonus: int
    price: int

class GameDetail(BaseModel):
    id: str
    name: str
    slug: str
    image_url: str
    popular: bool
    active: bool
    packages: List[Package]

class TransactionCreate(BaseModel):
    game_id: str
    package_id: str
    user_game_id: str
    server_id: str
    payment_method: str

class Transaction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    user_id: str
    game_id: str
    package_id: str
    user_game_id: str
    server_id: str
    payment_method: str
    status: str
    transaction_number: str
    total_price: int
    game_name: Optional[str] = None
    package_name: Optional[str] = None
    created_at: str
    updated_at: str

# Helper functions
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_token(user_id: str) -> str:
    payload = {
        'user_id': user_id,
        'exp': datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get('user_id')
        if not user_id or user_id not in users_db:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid token')
        return users_db[user_id]
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Token expired')
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid token')

# Auth endpoints
@api_router.post('/auth/register', response_model=TokenResponse)
async def register(user_data: UserRegister):
    if any(u['email'] == user_data.email for u in users_db.values()):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Email already registered')
    
    user_id = str(uuid.uuid4())
    user = {
        'id': user_id,
        'email': user_data.email,
        'password_hash': hash_password(user_data.password),
        'name': user_data.name,
        'created_at': datetime.now(timezone.utc).isoformat()
    }
    users_db[user_id] = user
    
    token = create_token(user_id)
    user_response = UserResponse(
        id=user_id,
        email=user_data.email,
        name=user_data.name,
        created_at=user['created_at']
    )
    return TokenResponse(token=token, user=user_response)

@api_router.post('/auth/login', response_model=TokenResponse)
async def login(login_data: UserLogin):
    user = next((u for u in users_db.values() if u['email'] == login_data.email), None)
    if not user or not verify_password(login_data.password, user['password_hash']):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid credentials')
    
    token = create_token(user['id'])
    user_response = UserResponse(
        id=user['id'],
        email=user['email'],
        name=user['name'],
        created_at=user['created_at']
    )
    return TokenResponse(token=token, user=user_response)

@api_router.get('/auth/me', response_model=UserResponse)
async def get_me(current_user = Depends(get_current_user)):
    return UserResponse(
        id=current_user['id'],
        email=current_user['email'],
        name=current_user['name'],
        created_at=current_user['created_at']
    )

# Games endpoints
@api_router.get('/games', response_model=List[Game])
async def get_games():
    return [game for game in GAMES_DATA if game['active']]

@api_router.get('/games/{slug}', response_model=GameDetail)
async def get_game_detail(slug: str):
    game = next((g for g in GAMES_DATA if g['slug'] == slug and g['active']), None)
    if not game:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Game not found')
    
    packages = [pkg for pkg in PACKAGES_DATA if pkg['game_id'] == game['id']]
    return {**game, 'packages': packages}

# Transaction endpoints
@api_router.post('/transactions', response_model=Transaction)
async def create_transaction(transaction_data: TransactionCreate, current_user = Depends(get_current_user)):
    game = next((g for g in GAMES_DATA if g['id'] == transaction_data.game_id), None)
    if not game:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Game not found')
    
    package = next((p for p in PACKAGES_DATA if p['id'] == transaction_data.package_id and p['game_id'] == transaction_data.game_id), None)
    if not package:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Package not found')
    
    transaction_id = str(uuid.uuid4())
    transaction_number = f"TRX{uuid.uuid4().hex[:12].upper()}"
    now = datetime.now(timezone.utc).isoformat()
    
    transaction = {
        'id': transaction_id,
        'user_id': current_user['id'],
        'game_id': transaction_data.game_id,
        'package_id': transaction_data.package_id,
        'user_game_id': transaction_data.user_game_id,
        'server_id': transaction_data.server_id,
        'payment_method': transaction_data.payment_method,
        'status': 'PENDING',
        'transaction_number': transaction_number,
        'total_price': package['price'],
        'game_name': game['name'],
        'package_name': package['name'],
        'created_at': now,
        'updated_at': now
    }
    transactions_db[transaction_id] = transaction
    return Transaction(**transaction)

@api_router.get('/transactions', response_model=List[Transaction])
async def get_transactions(current_user = Depends(get_current_user)):
    user_transactions = [t for t in transactions_db.values() if t['user_id'] == current_user['id']]
    return sorted(user_transactions, key=lambda x: x['created_at'], reverse=True)

@api_router.get('/transactions/{transaction_id}', response_model=Transaction)
async def get_transaction(transaction_id: str, current_user = Depends(get_current_user)):
    transaction = transactions_db.get(transaction_id)
    if not transaction or transaction['user_id'] != current_user['id']:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Transaction not found')
    return Transaction(**transaction)

@api_router.put('/transactions/{transaction_id}/simulate-payment', response_model=Transaction)
async def simulate_payment(transaction_id: str, current_user = Depends(get_current_user)):
    transaction = transactions_db.get(transaction_id)
    if not transaction or transaction['user_id'] != current_user['id']:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Transaction not found')
    
    new_status = 'PROCESSING' if transaction['status'] == 'PENDING' else 'COMPLETED'
    transaction['status'] = new_status
    transaction['updated_at'] = datetime.now(timezone.utc).isoformat()
    
    return Transaction(**transaction)

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.get("/")
async def root():
    return {"message": "TopupGame API is running", "docs": "/docs"}