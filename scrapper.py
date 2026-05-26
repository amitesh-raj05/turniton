import requests
import time
import os
from sqlalchemy.orm import Session
from database import SessionLocal
from models import Artist, Album, Track, TrackArtist


HEADERS = {"User-Agent": "MyIndianMusicApp/1.0 ( raazamitesh9@gmail.com )"} # Put your email here!
START_YEAR = 1940
END_YEAR = 2026
CHECKPOINT_FILE = "scraper_checkpoint.txt"

# --- CHECKPOINT LOGIC ---
def get_start_year():
    """Reads the checkpoint file to see where we left off."""
    if os.path.exists(CHECKPOINT_FILE):
        with open(CHECKPOINT_FILE, "r") as file:
            year = file.read().strip()
            if year.isdigit():
                print(f"🔄 Resuming from checkpoint: Year {year}")
                return int(year)
    return START_YEAR

def save_checkpoint(year):
    """Saves the completed year to the text file."""
    with open(CHECKPOINT_FILE, "w") as file:
        file.write(str(year))

# --- DATABASE UPSERT HELPERS ---
def get_or_create_artist(db: Session, mbid: str, name: str):
    """Checks if an artist exists by their MusicBrainz ID. If not, creates them."""
    artist = db.query(Artist).filter(Artist.musicbrainz_id == mbid).first()
    if not artist:
        artist = Artist(name=name, musicbrainz_id=mbid)
        db.add(artist)
        db.commit() # Commit immediately so we have the ID for the junction table
    return artist

def get_or_create_album(db: Session, title: str, year: int):
    """Checks if an album exists by Title and Year."""
    album = db.query(Album).filter(Album.title == title, Album.release_year == year).first()
    if not album:
        album = Album(title=title, release_year=year)
        db.add(album)
        db.commit()
    return album

def get_or_create_track(db: Session, title: str, duration: int, album_id: str):
    """Checks if a track already exists in this specific album."""
    track = db.query(Track).filter(Track.title == title, Track.album_id == album_id).first()
    if not track:
        track = Track(title=title, duration_ms=duration, album_id=album_id)
        db.add(track)
        db.commit()
    return track

# --- MAIN SCRAPER LOGIC ---
def scrape_musicbrainz():
    current_year = get_start_year()
    db = SessionLocal() # Open a connection to CockroachDB

    try:
        for year in range(current_year, END_YEAR + 1):
            print(f"\n🚀 --- STARTING YEAR: {year} ---")
            offset = 0
            limit = 100 # Max allowed by MusicBrainz

            while True:
                print(f"   Fetching {limit} tracks (Offset: {offset})...")
                url = "https://musicbrainz.org/ws/2/recording/"
                params = {
                    "query": f"date:{year} AND country:IN AND (language:hin OR language:urd OR language:pan OR tag:bollywood OR tag:filmi)",
                    "fmt": "json",
                    "limit": limit,
                    "offset": offset
                }

                # Make the API call
                response = requests.get(url, headers=HEADERS, params=params)
                
                if response.status_code != 200:
                    print(f"❌ API Error {response.status_code}. Waiting 5 seconds before retry...")
                    time.sleep(5)
                    continue # Try the exact same request again

                data = response.json()
                recordings = data.get("recordings", [])

                # If the page is empty, we have finished this year!
                if not recordings:
                    print(f"✅ Finished year {year}! Moving to next year.")
                    save_checkpoint(year)
                    break 

                # Process each track in the 100-track chunk
                for track_data in recordings:
                    track_title = track_data.get("title", "Unknown")
                    duration_ms = track_data.get("length") # Might be None

                    # 1. Parse the Album (Release)
                    releases = track_data.get("releases", [])
                    if not releases:
                        continue # Skip tracks that don't belong to any album
                    
                    album_title = releases[0].get("title", "Unknown Album")
                    
                    # 2. Parse the Artist
                    artist_credits = track_data.get("artist-credit", [])
                    if not artist_credits:
                        continue
                    
                    # We will just grab the primary artist for this foundation
                    primary_artist = artist_credits[0].get("artist", {})
                    artist_name = primary_artist.get("name", "Unknown Artist")
                    artist_mbid = primary_artist.get("id")

                    if not artist_mbid:
                        continue

                    # 3. Database Insertion (The Strict Order)
                    album_obj = get_or_create_album(db, album_title, year)
                    artist_obj = get_or_create_artist(db, artist_mbid, artist_name)
                    track_obj = get_or_create_track(db, track_title, duration_ms, album_obj.album_id)

                    # 4. Create the Junction Link (Track <-> Artist)
                    # Check if this exact link already exists to avoid duplicates
                    existing_link = db.query(TrackArtist).filter(
                        TrackArtist.track_id == track_obj.track_id, 
                        TrackArtist.artist_id == artist_obj.artist_id
                    ).first()

                    if not existing_link:
                        link = TrackArtist(track_id=track_obj.track_id, artist_id=artist_obj.artist_id, role="Primary Artist")
                        db.add(link)
                        db.commit()

                # Increase offset to get the next page
                offset += limit
                
                # CRITICAL: Sleep to respect rate limits and avoid getting banned
                time.sleep(1.2) 

    except KeyboardInterrupt:
        print("\n🛑 Scraper manually stopped by user. Checkpoint saved safely.")
    except Exception as e:
        print(f"\n❌ FATAL ERROR: {e}")
    finally:
        db.close() # Always close the database connection when done

if __name__ == "__main__":
    scrape_musicbrainz()