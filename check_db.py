from database import engine
from sqlalchemy import text

with engine.connect() as connection:
    # We write raw SQL to count the rows
    tracks = connection.execute(text("SELECT COUNT(*) FROM tracks")).scalar()
    artists = connection.execute(text("SELECT COUNT(*) FROM artists")).scalar()
    
    print("\n📊 --- DATABASE STATS ---")
    print(f"🎵 Total Tracks Saved: {tracks}")
    print(f"🎤 Total Artists Saved: {artists}\n")