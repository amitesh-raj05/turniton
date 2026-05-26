from database import engine
from models import Base

print("⚠️ WARNING: Wiping the database clean...")

# This command finds all your models and permanently deletes their tables
Base.metadata.drop_all(bind=engine)
print("🗑️ All old tables and data have been dropped!")

print("⏳ Rebuilding empty tables from your blueprint...")
# This recreates the empty architecture
Base.metadata.create_all(bind=engine)

print("✅ SUCCESS! Your database is completely fresh and ready.")