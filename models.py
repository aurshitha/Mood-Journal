### models.py

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# Initialize SQLAlchemy instance
# This will be imported and initialized in app.py

db = SQLAlchemy()

# User model to store registered users
class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)  # Unique ID for each user
    username = db.Column(db.String(80), unique=True, nullable=False)  # User's login name
    name = db.Column(db.String(100)) 
    password = db.Column(db.String(200), nullable=False)  # Hashed password

    # Relationship: one user can have many mood entries and responses
    moods = db.relationship('MoodEntry', backref='user', lazy=True)
    responses = db.relationship('Response', backref='user', lazy=True)

    def __repr__(self):
        return f"<User {self.username}>"

# MoodEntry model to store each mood submission
class MoodEntry(db.Model):
    __tablename__ = 'mood_entries'

    id = db.Column(db.Integer, primary_key=True)  # Unique ID for each entry
    username = db.Column(db.String(80), db.ForeignKey('users.username'), nullable=False)  # Link to User

    # Mood can be emoji key or text description
    mood = db.Column(db.String(20), nullable=False)
    mood_text = db.Column(db.Text, nullable=True)  # Optional longer text
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)  # When entry was made

    def __repr__(self):
        return f"<MoodEntry {self.username} - {self.mood} at {self.timestamp}>"

# Response model to store answers to generated questions
class Response(db.Model):
    __tablename__ = 'responses'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), db.ForeignKey('users.username'), nullable=False)
    date = db.Column(db.Date, default=datetime.utcnow().date())  # Date of response
    question = db.Column(db.Text, nullable=False)  # The generated question text
    answer = db.Column(db.Text, nullable=False)  # User's answer

    def __repr__(self):
        return f"<Response {self.username} on {self.date}>"
