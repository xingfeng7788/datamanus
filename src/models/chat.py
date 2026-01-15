from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum
from sqlalchemy.dialects.mysql import LONGTEXT
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from src.database import Base
from src.utils.datetime_utils import get_cst_now
import enum

class MessageRole(str, enum.Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"

class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=get_cst_now)
    updated_at = Column(DateTime, default=get_cst_now, onupdate=get_cst_now)

    user = relationship("User", backref="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")

class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False, index=True)
    role = Column(String(50), nullable=False) # user, assistant
    content = Column(LONGTEXT, nullable=False) # JSON string or plain text
    report = Column(LONGTEXT, nullable=True) # Final report content (Markdown)
    # We might want to store type (text, image) but content can be a JSON blob for flexibility
    created_at = Column(DateTime, default=get_cst_now)

    conversation = relationship("Conversation", back_populates="messages")
