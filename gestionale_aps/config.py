import os
import secrets

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.abspath(os.path.dirname(__file__)), '.env'))

class Config:
    # Senza SECRET_KEY nell'ambiente se ne genera una casuale, diversa a ogni avvio
    SECRET_KEY = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///' + os.path.join(os.path.abspath(os.path.dirname(__file__)), 'data/app.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
