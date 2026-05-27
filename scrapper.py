import requests
import time
import os
from sqlalchemy.orm import Session
from database import SessionLocal
from models import Artist, Album, Track, TrackArtist

# --- CONFIGURATION ---
# IMPORTANT: Put your actual email here so MusicBrainz doesn't block you!
HEADERS = {"User-Agent": "MyIndianMusicApp/1.0 ( raazamitesh9@gmail.com )"} 
START_YEAR = 1940
END_YEAR = 2026
CHECKPOINT_FILE = "scraper_checkpoint.txt"

# --- CHECKPOINT LOGIC ---
def get_start_year():
    if os.path.exists(CHECKPOINT_FILE):
        with open(CHECKPOINT_FILE, "r") as file:
            year = file.read().strip()
            if year.isdigit():
                print(f"🔄 Resuming from checkpoint: Year {int(year)+1}")
                return int(year)+1
    return START_YEAR

def save_checkpoint(year):
    with open(CHECKPOINT_FILE, "w") as file:
        file.write(str(year))

# --- DATABASE UPSERT HELPERS ---
def get_or_create_artist(db: Session, mbid: str, name: str):
    artist = db.query(Artist).filter(Artist.musicbrainz_id == mbid).first()
    if not artist:
        artist = Artist(name=name, musicbrainz_id=mbid)
        db.add(artist)
        db.commit() 
    return artist

def get_or_create_album(db: Session, title: str, year: int):
    album = db.query(Album).filter(Album.title == title, Album.release_year == year).first()
    if not album:
        album = Album(title=title, release_year=year)
        db.add(album)
        db.commit()
    return album

def get_or_create_track(db: Session, title: str, duration: int, album_id: str):
    track = db.query(Track).filter(Track.title == title, Track.album_id == album_id).first()
    if not track:
        track = Track(title=title, duration_ms=duration, album_id=album_id)
        db.add(track)
        db.commit()
    return track

# --- MAIN SCRAPER LOGIC ---
def scrape_musicbrainz():
    current_year = get_start_year()
    db = SessionLocal() 

    try:
        for year in range(current_year, END_YEAR + 1):
            print(f"\n🚀 --- STARTING YEAR: {year} ---")
            offset = 0
            limit = 100 

            while True:
                print(f"   Fetching 100 tracks (Offset: {offset})...")
                
                # We pull EVERYTHING from India for this year
                url = "https://musicbrainz.org/ws/2/recording/"
                params = {
                    "query": f"date:{year} AND country:IN",
                    "fmt": "json",
                    "limit": limit,
                    "offset": offset
                }

                response = requests.get(url, headers=HEADERS, params=params)
                
                if response.status_code != 200:
                    print(f"❌ API Error {response.status_code}. Waiting 5 seconds before retry...")
                    time.sleep(5)
                    continue 

                data = response.json()
                recordings = data.get("recordings", [])

                if not recordings:
                    print(f"✅ Finished year {year}! Saving checkpoint.")
                    save_checkpoint(year)
                    break 

                for track_data in recordings:
                    
                    # --- THE EXPLICIT LANGUAGE FILTER ---
                    track_languages = track_data.get("languages", []) 
                    track_lang = track_languages[0] if track_languages else None

                    # We include "pan" (Standard Punjabi) and "pnb" (Western Punjabi) just to be safe
                    allowed_languages = ["hin", "urd", "pan", "pnb"]

                    # Logic: If it HAS a tag, and that tag is NOT in our allowed list, skip it!
                    # (This automatically means if track_lang is None, it safely bypasses this and gets saved)
                    if track_lang is not None and track_lang not in allowed_languages:
                        continue 
                    # ------------------------------------

                    track_title = track_data.get("title", "Unknown")
                    duration_ms = track_data.get("length") 

                    releases = track_data.get("releases", [])
                    if not releases:
                        continue 
                    
                    album_title = releases[0].get("title", "Unknown Album")
                    
                    artist_credits = track_data.get("artist-credit", [])
                    if not artist_credits:
                        continue
                    
                    primary_artist = artist_credits[0].get("artist", {})
                    artist_name = primary_artist.get("name", "Unknown Artist")
                    artist_mbid = primary_artist.get("id")

                    if not artist_mbid:
                        continue

                    # --- DATABASE INSERTION ---
                    album_obj = get_or_create_album(db, album_title, year)
                    artist_obj = get_or_create_artist(db, artist_mbid, artist_name)
                    track_obj = get_or_create_track(db, track_title, duration_ms, album_obj.album_id)

                    existing_link = db.query(TrackArtist).filter(
                        TrackArtist.track_id == track_obj.track_id, 
                        TrackArtist.artist_id == artist_obj.artist_id
                    ).first()

                    if not existing_link:
                        link = TrackArtist(track_id=track_obj.track_id, artist_id=artist_obj.artist_id, role="Primary Artist")
                        db.add(link)
                        db.commit()

                offset += limit
                time.sleep(1.2) 

    except KeyboardInterrupt:
        print("\n🛑 Scraper manually stopped by user. Checkpoint saved safely.")
    except Exception as e:
        print(f"\n❌ FATAL ERROR: {e}")
    finally:
        db.close() 

if __name__ == "__main__":
    scrape_musicbrainz()