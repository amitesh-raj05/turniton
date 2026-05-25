from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Replace with your actual PostgreSQL username, password, and database name
SQLALCHEMY_DATABASE_URL = "cockroachdb://amitesh:4FLFSX96-hLcTvBw0TI77Q@music-app-db-26828.j77.aws-ap-south-1.cockroachlabs.cloud:26257/defaultdb?sslmode=verify-full"

# The Engine is the core interface to the database
engine = create_engine(SQLALCHEMY_DATABASE_URL, pool_pre_ping=True)

# The SessionLocal class creates actual database sessions for our API requests
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# All of our database models will inherit from this Base class
Base = declarative_base()