from database import engine
# We import Base from models so it knows about all the tables we defined
from models import Base 

print("⏳ Pushing schema to the cloud database...")

# This single line looks at all your models and creates the tables if they don't exist
Base.metadata.create_all(bind=engine)

print("✅ SUCCESS! All tables have been created.")