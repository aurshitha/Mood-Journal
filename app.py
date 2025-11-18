from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import requests
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Initialize Flask application
app = Flask(__name__)
# app.secret_key = os.getenv('SECRET_KEY', 'dev_secret')  # Secure key for session management
app.secret_key = 'moodjournal$2025@secret!'

# Configure SQLAlchemy to use SQLite database
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///mood.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False  # Disable event system for performance

# Import and initialize the database object
from models import db, User, MoodEntry, Response

db.init_app(app)  # Register SQLAlchemy with Flask

# Create all tables if they don't exist
with app.app_context():
    db.create_all()

# Hugging Face API key from environment
HUGGINGFACE_API_KEY = os.getenv('HF_API_TOKEN')

# Function to generate questions via Hugging Face model
def generate_questions(prompt):
    API_URL = "https://api-inference.huggingface.co/models/valhalla/t5-base-qg-hl"
    headers = {"Authorization": f"Bearer {HUGGINGFACE_API_KEY}"}

    # valhalla/t5-base-qg-hl expects input with answers highlighted between <hl> tags.
    # For simplicity, just pass the prompt directly. You can improve by adding <hl> tags if you want.
    payload = {
        "inputs": prompt,
        "parameters": {
            "max_new_tokens": 100,
            "temperature": 0.7,
        }
    }

    try:
        response = requests.post(API_URL, headers=headers, json=payload)
        response.raise_for_status()
        output = response.json()

        # output is usually a list of dict with 'generated_text' key
        if isinstance(output, list) and "generated_text" in output[0]:
            generated_text = output[0]["generated_text"]
            # Split into questions assuming they are separated by question marks or newlines
            questions = [q.strip() + '?' for q in generated_text.split('?') if q.strip()]
            return questions
        elif isinstance(output, dict) and "generated_text" in output:
            generated_text = output["generated_text"]
            questions = [q.strip() + '?' for q in generated_text.split('?') if q.strip()]
            return questions
        else:
            print("Unexpected output format:", output)
    except Exception as e:
        print(f"Question generation error: {e}")
    return []


# ----- Routes -----

# Landing page
@app.route('/')
def landing():
    return render_template('landing.html')  # Show the landing template

# Unified login/register endpoint
@app.route('/auth', methods=['GET', 'POST'])
def auth():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        action = request.form['action']

        if action == 'login':
            # Find user by username
            user = User.query.filter_by(username=username).first()
            # Check password hash
            if user and check_password_hash(user.password, password):
                session['user'] = username  # Store username in session
                return redirect(url_for('submit_mood'))
            return render_template('auth.html', form_type='register', error='Invalid credentials')

        elif action == 'register':
            name = request.form.get('name', '').strip()
            if not name:
                return render_template('auth.html', form_type='register', error='Name is required.', username=username)
            if User.query.filter_by(username=username).first():
                return render_template('auth.html', form_type='login', error='User exists')
            
            hashed_pw = generate_password_hash(password)
            new_user = User(username=username, name=name, password=hashed_pw)
            db.session.add(new_user)
            db.session.commit()
            return render_template('auth.html', form_type='login', message='Registered successfully. Please login.')


    return render_template('auth.html', form_type='login')

# Logout route
@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('auth'))

# Account page
@app.route('/account')
def account():
    if 'user' not in session:
        return redirect(url_for('auth'))
    return render_template('account.html', user=session['user'])

# Dashboard showing past responses
@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('auth'))
    # Fetch latest responses for the user
    entries = Response.query.filter_by(username=session['user']).order_by(Response.date.desc()).all()
    return render_template('dashboard.html', entries=entries)

# Mood submission page
@app.route('/submit-mood', methods=['GET', 'POST'])
def submit_mood():
    if 'user' not in session:
        return redirect(url_for('auth'))

    if request.method == 'POST':
        mood = request.form.get('mood')  # Emoji or mood keyword
        mood_text = request.form.get('moodText')  # Optional descriptive text
        # Create and save MoodEntry object
        entry = MoodEntry(username=session['user'], mood=mood, mood_text=mood_text)
        db.session.add(entry)
        db.session.commit()
        return redirect(url_for('questions'))

    return render_template('submit_mood.html')

# Questions page to show generated questions
@app.route('/questions', methods=['GET'])
def questions():
    if 'user' not in session:
        return redirect(url_for('auth'))
    last = MoodEntry.query.filter_by(username=session['user']).order_by(MoodEntry.timestamp.desc()).first()
    prompt = last.mood_text or f"I feel {last.mood} today."
    print("Prompt sent to HF model:", prompt)
    qs = generate_questions(prompt)
    print("Questions generated:", qs)
    return render_template('questions.html', questions=qs)


# Submit answers and store them
@app.route('/submit_answers', methods=['POST'])
def submit_answers():
    if 'user' not in session:
        return redirect(url_for('auth'))
    today = datetime.utcnow().date()
    for q, a in request.form.items():
        resp = Response(username=session['user'], date=today, question=q, answer=a)
        db.session.add(resp)
    db.session.commit()
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(debug=True)