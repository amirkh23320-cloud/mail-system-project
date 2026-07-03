from fastapi import FastAPI, Depends, HTTPException, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from database import engine, Base, get_db
import models, schemas
from passlib.context import CryptContext
from jose import jwt
import uuid
import shutil
import os

Base.metadata.create_all(bind=engine)
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = "SUPER_SECRET_KEY_FOR_TEACHER"
ALGORITHM = "HS256"
UPLOAD_DIR = "/app/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/register")
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.username == user.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Username taken")
    hashed_pw = pwd_context.hash(user.password)
    new_user = models.User(username=user.username, password_hash=hashed_pw)
    db.add(new_user)
    db.commit()
    return {"message": "Registered successfully"}

@app.post("/login")
def login(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.username == user.username).first()
    if not db_user or not pwd_context.verify(user.password, db_user.password_hash):
        raise HTTPException(status_code=400, detail="Invalid credentials")
    token = jwt.encode({"user_id": str(db_user.id), "username": db_user.username}, SECRET_KEY, algorithm=ALGORITHM)
    return {"access_token": token}

@app.post("/letters/send")
async def send_letter(
    receiver_username: str = Form(...),
    subject: str = Form(...),
    body: str = Form(...),
    file: UploadFile = File(None),
    token: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        sender_id = payload.get("user_id")
    except:
        raise HTTPException(status_code=401, detail="Invalid token")

    receiver = db.query(models.User).filter(models.User.username == receiver_username).first()
    if not receiver:
        raise HTTPException(status_code=404, detail="Receiver not found")

    attachment_id = None
    if file:
        file_id = uuid.uuid4()
        file_path = os.path.join(UPLOAD_DIR, f"{file_id}_{file.filename}")
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        db_attachment = models.Attachment(id=file_id, file_name=file.filename, file_path=file_path)
        db.add(db_attachment)
        db.commit()
        attachment_id = db_attachment.id

    new_letter = models.Letter(
        subject=subject,
        body=body,
        sender_id=uuid.UUID(sender_id),
        receiver_id=receiver.id,
        attachment_id=attachment_id
    )
    db.add(new_letter)
    db.commit()
    return {"message": "Sent successfully"}

@app.get("/letters/inbox")
def get_inbox(token: str, db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("user_id")
    except:
        raise HTTPException(status_code=401, detail="Invalid token")

    letters = db.query(models.Letter).filter(models.Letter.receiver_id == uuid.UUID(user_id)).all()
    result = []
    for l in letters:
        sender = db.query(models.User).filter(models.User.id == l.sender_id).first()
        attachment = db.query(models.Attachment).filter(models.Attachment.id == l.attachment_id).first() if l.attachment_id else None
        result.append({
            "id": str(l.id),
            "subject": l.subject,
            "body": l.body,
            "sender": sender.username,
            "attachment": attachment.file_name if attachment else None,
            "created_at": l.created_at.strftime("%Y-%m-%d %H:%M:%S")
        })
    return result
