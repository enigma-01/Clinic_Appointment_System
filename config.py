import os

class Config:
    SECRET_KEY = "careplus-development-secret-key"

    SQLALCHEMY_DATABASE_URI = (
    "postgresql+psycopg2://postgres:shreeni2004@localhost:5432/careplus_db"
)


    SQLALCHEMY_TRACK_MODIFICATIONS = False
