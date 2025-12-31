from fastapi import FastAPI, APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import StreamingResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
from jose import JWTError, jwt
import shutil
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()
SECRET_KEY = os.environ.get("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# File upload directory
UPLOAD_DIR = ROOT_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")

# Models
class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str
    hashed_password: str
    role: str = "admin"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserCreate(BaseModel):
    username: str
    password: str
    role: str = "admin"

class UserLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user: dict

class Ticket(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    ticket_number: str
    date: str
    contact_mode: str
    status: str
    problem_reported_time: str
    responded_time: str
    time_spent_to_resolve: str
    partner_name: str
    issue_reported_by: str
    project: str
    issue_category: str
    root_cause: str
    problem_statement: str
    remarks: str
    attachments: List[str] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class TicketCreate(BaseModel):
    date: str
    contact_mode: str
    status: str
    problem_reported_time: str
    responded_time: str
    time_spent_to_resolve: str
    partner_name: str
    issue_reported_by: str
    project: str
    issue_category: str
    root_cause: str
    problem_statement: str
    remarks: str

class TicketUpdate(BaseModel):
    date: Optional[str] = None
    contact_mode: Optional[str] = None
    status: Optional[str] = None
    problem_reported_time: Optional[str] = None
    responded_time: Optional[str] = None
    time_spent_to_resolve: Optional[str] = None
    partner_name: Optional[str] = None
    issue_reported_by: Optional[str] = None
    project: Optional[str] = None
    issue_category: Optional[str] = None
    root_cause: Optional[str] = None
    problem_statement: Optional[str] = None
    remarks: Optional[str] = None

class DashboardStats(BaseModel):
    total_tickets: int
    open_issues: int
    in_progress: int
    resolved: int
    closed: int

# Helper functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = await db.users.find_one({"username": username}, {"_id": 0})
    if user is None:
        raise credentials_exception
    return user

# Generate ticket number
async def generate_ticket_number():
    count = await db.tickets.count_documents({})
    return f"TKT-{count + 1:03d}"

# Initialize default admin user
@app.on_event("startup")
async def startup_event():
    admin_exists = await db.users.find_one({"username": "admin"})
    if not admin_exists:
        admin_user = User(
            username="admin",
            hashed_password=get_password_hash("support@9078"),
            role="super_admin"
        )
        doc = admin_user.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        await db.users.insert_one(doc)
        logging.info("Default super admin created")

# Authentication endpoints
@api_router.post("/auth/login", response_model=Token)
async def login(user_login: UserLogin):
    user = await db.users.find_one({"username": user_login.username}, {"_id": 0})
    if not user or not verify_password(user_login.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["username"]}, expires_delta=access_token_expires
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user["id"],
            "username": user["username"],
            "role": user["role"]
        }
    }

@api_router.get("/auth/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    return {
        "id": current_user["id"],
        "username": current_user["username"],
        "role": current_user["role"]
    }

# Ticket endpoints
@api_router.post("/tickets")
async def create_ticket(
    date: str = Form(...),
    contact_mode: str = Form(...),
    status: str = Form(...),
    problem_reported_time: str = Form(...),
    responded_time: str = Form(...),
    time_spent_to_resolve: str = Form(...),
    partner_name: str = Form(...),
    issue_reported_by: str = Form(...),
    project: str = Form(...),
    issue_category: str = Form(...),
    root_cause: str = Form(...),
    problem_statement: str = Form(...),
    remarks: str = Form(...),
    files: List[UploadFile] = File(None),
    current_user: dict = Depends(get_current_user)
):
    ticket_number = await generate_ticket_number()
    
    attachments = []
    if files:
        for file in files:
            if file.filename:
                file_path = UPLOAD_DIR / f"{uuid.uuid4()}_{file.filename}"
                with open(file_path, "wb") as buffer:
                    shutil.copyfileobj(file.file, buffer)
                attachments.append(str(file_path.name))
    
    ticket = Ticket(
        ticket_number=ticket_number,
        date=date,
        contact_mode=contact_mode,
        status=status,
        problem_reported_time=problem_reported_time,
        responded_time=responded_time,
        time_spent_to_resolve=time_spent_to_resolve,
        partner_name=partner_name,
        issue_reported_by=issue_reported_by,
        project=project,
        issue_category=issue_category,
        root_cause=root_cause,
        problem_statement=problem_statement,
        remarks=remarks,
        attachments=attachments
    )
    
    doc = ticket.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    
    await db.tickets.insert_one(doc)
    return ticket

@api_router.get("/tickets")
async def get_tickets(
    month: Optional[str] = None,
    year: Optional[str] = None,
    status_filter: Optional[str] = None,
    category: Optional[str] = None,
    partner: Optional[str] = None,
    mode: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {}
    
    if month and year:
        query["date"] = {"$regex": f"{month}/{year}"}
    elif year:
        query["date"] = {"$regex": f"/{year}"}
    
    if status_filter:
        query["status"] = status_filter
    
    if category:
        query["issue_category"] = category
    
    if partner:
        query["partner_name"] = partner
    
    if mode:
        query["contact_mode"] = mode
    
    tickets = await db.tickets.find(query, {"_id": 0}).sort("created_at", -1).to_list(1000)
    
    for ticket in tickets:
        if isinstance(ticket.get('created_at'), str):
            ticket['created_at'] = datetime.fromisoformat(ticket['created_at'])
        if isinstance(ticket.get('updated_at'), str):
            ticket['updated_at'] = datetime.fromisoformat(ticket['updated_at'])
    
    return tickets

@api_router.get("/tickets/{ticket_id}")
async def get_ticket(ticket_id: str, current_user: dict = Depends(get_current_user)):
    ticket = await db.tickets.find_one({"id": ticket_id}, {"_id": 0})
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    if isinstance(ticket.get('created_at'), str):
        ticket['created_at'] = datetime.fromisoformat(ticket['created_at'])
    if isinstance(ticket.get('updated_at'), str):
        ticket['updated_at'] = datetime.fromisoformat(ticket['updated_at'])
    
    return ticket

@api_router.put("/tickets/{ticket_id}")
async def update_ticket(
    ticket_id: str,
    date: Optional[str] = Form(None),
    contact_mode: Optional[str] = Form(None),
    status: Optional[str] = Form(None),
    problem_reported_time: Optional[str] = Form(None),
    responded_time: Optional[str] = Form(None),
    time_spent_to_resolve: Optional[str] = Form(None),
    partner_name: Optional[str] = Form(None),
    issue_reported_by: Optional[str] = Form(None),
    project: Optional[str] = Form(None),
    issue_category: Optional[str] = Form(None),
    root_cause: Optional[str] = Form(None),
    problem_statement: Optional[str] = Form(None),
    remarks: Optional[str] = Form(None),
    files: List[UploadFile] = File(None),
    current_user: dict = Depends(get_current_user)
):
    update_data = {}
    if date is not None:
        update_data["date"] = date
    if contact_mode is not None:
        update_data["contact_mode"] = contact_mode
    if status is not None:
        update_data["status"] = status
    if problem_reported_time is not None:
        update_data["problem_reported_time"] = problem_reported_time
    if responded_time is not None:
        update_data["responded_time"] = responded_time
    if time_spent_to_resolve is not None:
        update_data["time_spent_to_resolve"] = time_spent_to_resolve
    if partner_name is not None:
        update_data["partner_name"] = partner_name
    if issue_reported_by is not None:
        update_data["issue_reported_by"] = issue_reported_by
    if project is not None:
        update_data["project"] = project
    if issue_category is not None:
        update_data["issue_category"] = issue_category
    if root_cause is not None:
        update_data["root_cause"] = root_cause
    if problem_statement is not None:
        update_data["problem_statement"] = problem_statement
    if remarks is not None:
        update_data["remarks"] = remarks
    
    if files:
        ticket = await db.tickets.find_one({"id": ticket_id}, {"_id": 0})
        if ticket:
            existing_attachments = ticket.get("attachments", [])
            for file in files:
                if file.filename:
                    file_path = UPLOAD_DIR / f"{uuid.uuid4()}_{file.filename}"
                    with open(file_path, "wb") as buffer:
                        shutil.copyfileobj(file.file, buffer)
                    existing_attachments.append(str(file_path.name))
            update_data["attachments"] = existing_attachments
    
    if update_data:
        update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
        result = await db.tickets.update_one({"id": ticket_id}, {"$set": update_data})
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Ticket not found")
    
    ticket = await db.tickets.find_one({"id": ticket_id}, {"_id": 0})
    if isinstance(ticket.get('created_at'), str):
        ticket['created_at'] = datetime.fromisoformat(ticket['created_at'])
    if isinstance(ticket.get('updated_at'), str):
        ticket['updated_at'] = datetime.fromisoformat(ticket['updated_at'])
    
    return ticket

@api_router.delete("/tickets/{ticket_id}")
async def delete_ticket(ticket_id: str, current_user: dict = Depends(get_current_user)):
    result = await db.tickets.delete_one({"id": ticket_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return {"message": "Ticket deleted successfully"}

# Analytics endpoints
@api_router.get("/analytics/dashboard", response_model=DashboardStats)
async def get_dashboard_stats(current_user: dict = Depends(get_current_user)):
    total = await db.tickets.count_documents({})
    open_issues = await db.tickets.count_documents({"status": "Open"})
    in_progress = await db.tickets.count_documents({"status": "In Progress"})
    resolved = await db.tickets.count_documents({"status": "Resolved"})
    closed = await db.tickets.count_documents({"status": "Closed"})
    
    return {
        "total_tickets": total,
        "open_issues": open_issues,
        "in_progress": in_progress,
        "resolved": resolved,
        "closed": closed
    }

@api_router.get("/analytics/charts")
async def get_charts_data(current_user: dict = Depends(get_current_user)):
    tickets = await db.tickets.find({}, {"_id": 0}).to_list(1000)
    
    # Issues by Category
    category_counts = {}
    for ticket in tickets:
        cat = ticket.get("issue_category", "Unknown")
        category_counts[cat] = category_counts.get(cat, 0) + 1
    
    # Status Distribution
    status_counts = {}
    for ticket in tickets:
        stat = ticket.get("status", "Unknown")
        status_counts[stat] = status_counts.get(stat, 0) + 1
    
    # Root Cause Analysis
    root_cause_counts = {}
    for ticket in tickets:
        rc = ticket.get("root_cause", "Unknown")
        root_cause_counts[rc] = root_cause_counts.get(rc, 0) + 1
    
    # Contact Mode
    mode_counts = {}
    for ticket in tickets:
        mode = ticket.get("contact_mode", "Unknown")
        mode_counts[mode] = mode_counts.get(mode, 0) + 1
    
    # Tickets by Partner
    partner_counts = {}
    for ticket in tickets:
        partner = ticket.get("partner_name", "Unknown")
        partner_counts[partner] = partner_counts.get(partner, 0) + 1
    
    return {
        "issues_by_category": category_counts,
        "status_distribution": status_counts,
        "root_cause_analysis": root_cause_counts,
        "contact_mode": mode_counts,
        "tickets_by_partner": partner_counts
    }

# Export endpoint
@api_router.get("/export/tickets")
async def export_tickets(
    month: Optional[str] = None,
    year: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {}
    if month and year:
        query["date"] = {"$regex": f"{month}/{year}"}
    elif year:
        query["date"] = {"$regex": f"/{year}"}
    
    tickets = await db.tickets.find(query, {"_id": 0}).sort("created_at", -1).to_list(1000)
    
    # Create Excel workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Tickets"
    
    # Headers
    headers = [
        "Ticket #", "Date", "Contact Mode", "Status", "Problem Reported Time",
        "Responded Time", "Time Spent", "Partner Name", "Issue Reported By",
        "Project", "Issue Category", "Root Cause", "Problem Statement", "Remarks"
    ]
    
    # Style headers
    header_fill = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")
    
    # Data rows
    for row_idx, ticket in enumerate(tickets, 2):
        ws.cell(row=row_idx, column=1, value=ticket.get("ticket_number", ""))
        ws.cell(row=row_idx, column=2, value=ticket.get("date", ""))
        ws.cell(row=row_idx, column=3, value=ticket.get("contact_mode", ""))
        ws.cell(row=row_idx, column=4, value=ticket.get("status", ""))
        ws.cell(row=row_idx, column=5, value=ticket.get("problem_reported_time", ""))
        ws.cell(row=row_idx, column=6, value=ticket.get("responded_time", ""))
        ws.cell(row=row_idx, column=7, value=ticket.get("time_spent_to_resolve", ""))
        ws.cell(row=row_idx, column=8, value=ticket.get("partner_name", ""))
        ws.cell(row=row_idx, column=9, value=ticket.get("issue_reported_by", ""))
        ws.cell(row=row_idx, column=10, value=ticket.get("project", ""))
        ws.cell(row=row_idx, column=11, value=ticket.get("issue_category", ""))
        ws.cell(row=row_idx, column=12, value=ticket.get("root_cause", ""))
        ws.cell(row=row_idx, column=13, value=ticket.get("problem_statement", ""))
        ws.cell(row=row_idx, column=14, value=ticket.get("remarks", ""))
    
    # Adjust column widths
    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            if cell.value:
                max_length = max(max_length, len(str(cell.value)))
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column].width = adjusted_width
    
    # Save to BytesIO
    output = BytesIO()
    wb.save(output)
    output.seek(0)
    
    filename = f"tickets_{month}_{year}.xlsx" if month and year else f"tickets_{year}.xlsx" if year else "tickets_all.xlsx"
    
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

# Include router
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

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()