from flask_login import UserMixin
from app import db
import uuid
from datetime import datetime # Added
import pytz # Added

# Define Istanbul timezone
istanbul_tz = pytz.timezone('Europe/Istanbul')

def now_istanbul_naive():
    """Returns the current time in Istanbul, as a naive datetime object."""
    return datetime.now(istanbul_tz).replace(tzinfo=None)

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    surname = db.Column(db.String(100), nullable=False)
    photo = db.Column(db.String(255), nullable=False)
    last_login = db.Column(db.DateTime, nullable=True) # Manually set in routes
    created_at = db.Column(db.DateTime, default=now_istanbul_naive)
    updated_at = db.Column(db.DateTime, default=now_istanbul_naive, onupdate=now_istanbul_naive)
    is_deleted = db.Column(db.Boolean, default=False)

    def __str__(self):
        return self.name

    def get_id(self):
        return str(self.id)
    
    
class AudioFile(db.Model):
    __tablename__ = 'audio_files'
    id = db.Column(db.Integer, primary_key=True)
    uuid_filename = db.Column(db.String(36), unique=True, nullable=False, default= lambda  : str(uuid.uuid4()))
    orjinal_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    transcription_text = db.Column(db.Text, nullable=True)
    summary_type = db.Column(db.String(50), nullable=True)
    summary_text = db.Column(db.JSON, nullable=True)
    file_size_kb = db.Column(db.Float, nullable=False)
    duration_sec = db.Column(db.Float, nullable=False) # Original duration of the audio
    upload_timestamp = db.Column(db.DateTime, default=now_istanbul_naive)
    summary_completed_timestamp = db.Column(db.DateTime, nullable=True)
    processing_duration_seconds = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime, default=now_istanbul_naive)
    updated_at = db.Column(db.DateTime, default=now_istanbul_naive, onupdate=now_istanbul_naive)
    is_deleted = db.Column(db.Boolean, default=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user = db.relationship('User', backref=db.backref('audio_files', lazy=True))


class UserActivity(db.Model):
    __tablename__ = 'user_activities'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    activity = db.Column(db.String(255), nullable=False)
    timestamp = db.Column(db.DateTime, default=now_istanbul_naive)
    user = db.relationship('User', backref=db.backref('user_activities', lazy=True))
    
    
    
class Chat(db.Model):
    __tablename__ = 'chats'
    id = db.Column(db.Integer, primary_key=True)
    audio_file_id = db.Column(db.Integer, db.ForeignKey('audio_files.id'), unique=True, nullable=True) # Changed to nullable=True
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    subject = db.Column(db.String(200), nullable=True)
    created_at = db.Column(db.DateTime, default=now_istanbul_naive)
    updated_at = db.Column(db.DateTime, default=now_istanbul_naive, onupdate=now_istanbul_naive)
    audio_file = db.relationship('AudioFile', backref=db.backref('chat', uselist=False)) # Changed backref to 'chat' and uselist=False
    user = db.relationship('User', backref=db.backref('chats', lazy=True))
    
    # Add pdf_file_id and relationship to PDFFile
    pdf_file_id = db.Column(db.Integer, db.ForeignKey('pdf_files.id'), unique=True, nullable=True)
    pdf_file = db.relationship('PDFFile', backref=db.backref('chat', uselist=False))

    __table_args__ = (
        db.CheckConstraint(
            '(audio_file_id IS NOT NULL AND pdf_file_id IS NULL) OR (audio_file_id IS NULL AND pdf_file_id IS NOT NULL)',
            name='ck_chat_source_file_exclusive'
        ),
    )

class ChatMessage(db.Model):
    __tablename__ = 'chat_messages'
    id = db.Column(db.Integer, primary_key=True)
    chat_id = db.Column(db.Integer, db.ForeignKey('chats.id'), nullable=False)
    sender = db.Column(db.String(50), nullable=False)  # 'user' or 'ai'
    message = db.Column(db.Text, nullable=False)         # for user or ai messages
    timestamp = db.Column(db.DateTime, default=now_istanbul_naive)
    
    chat = db.relationship('Chat', backref=db.backref('messages', lazy=True, order_by="ChatMessage.timestamp"))

# New PDFFile Model
class PDFFile(db.Model):
    __tablename__ = 'pdf_files'
    id = db.Column(db.Integer, primary_key=True)
    uuid_filename = db.Column(db.String(36), unique=True, nullable=False, default=lambda: str(uuid.uuid4()))
    orjinal_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    extracted_text = db.Column(db.Text, nullable=True) # Full text from PDF
    summary_type = db.Column(db.String(50), nullable=True, default="pdf_summary") # Default summary type for PDFs
    summary_text = db.Column(db.JSON, nullable=True) # Summary generated by AI
    file_size_kb = db.Column(db.Float, nullable=True) # Size can be calculated similarly to audio
    page_count = db.Column(db.Integer, nullable=True) # Optional: number of pages
    upload_timestamp = db.Column(db.DateTime, default=now_istanbul_naive)
    summary_completed_timestamp = db.Column(db.DateTime, nullable=True)
    processing_duration_seconds = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime, default=now_istanbul_naive)
    updated_at = db.Column(db.DateTime, default=now_istanbul_naive, onupdate=now_istanbul_naive)
    is_deleted = db.Column(db.Boolean, default=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user = db.relationship('User', backref=db.backref('pdf_files', lazy=True))

    def __repr__(self):
        return f"<PDFFile {self.orjinal_filename}>"
