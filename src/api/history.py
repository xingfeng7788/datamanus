from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from pydantic import BaseModel
import json

from src.database import get_db
from src.models.user import User
from src.models.chat import Conversation, Message
from src.api.dependencies import get_current_user

router = APIRouter(prefix="/api/history", tags=["history"])

class MessageResponse(BaseModel):
    id: int
    role: str
    content: str
    report: Optional[str] = None
    created_at: str

    class Config:
        from_attributes = True

    @staticmethod
    def from_orm_custom(msg: Message):
        return MessageResponse(
            id=msg.id,
            role=msg.role,
            content=msg.content,
            report=msg.report,
            created_at=msg.created_at.isoformat() if msg.created_at else ""
        )

class ConversationResponse(BaseModel):
    id: int
    title: Optional[str]
    updated_at: str

    class Config:
        from_attributes = True
    
    @staticmethod
    def from_orm_custom(conv: Conversation):
        return ConversationResponse(
            id=conv.id,
            title=conv.title,
            updated_at=conv.updated_at.isoformat() if conv.updated_at else ""
        )

@router.get("/conversations", response_model=List[ConversationResponse])
def get_conversations(
    skip: int = 0, 
    limit: int = 50, 
    user: User = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    conversations = db.query(Conversation).filter(
        Conversation.user_id == user.id
    ).order_by(desc(Conversation.updated_at)).offset(skip).limit(limit).all()
    
    return [ConversationResponse.from_orm_custom(c) for c in conversations]

@router.get("/conversations/{conversation_id}", response_model=List[MessageResponse])
def get_conversation_messages(
    conversation_id: int, 
    user: User = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == user.id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.id).all()
    
    return [MessageResponse.from_orm_custom(m) for m in messages]

@router.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == user.id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    db.delete(conversation)
    db.commit()
    return {"status": "success"}
