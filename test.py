from database import engine
from sqlalchemy import text

try:
    # We attempt to connect to the cloud engine
    with engine.connect() as connection:
        # We run a simple SQL command to check the database version
        result = connection.execute(text("SELECT version();"))
        print("\n🎉 SUCCESS! Connected to the Cloud Database! 🎉")
        print("Database Info:", result.fetchone()[0], "\n")
        
except Exception as e:
    print("\n❌ CONNECTION FAILED! ❌")
    print("Error:", e, "\n")