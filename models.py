from sqlalchemy import Column, Integer, String, Float, ForeignKey
from sqlalchemy.orm import relationship
import uuid
from database import Base

# --- CORE TABLES ---

class Artist(Base):
    __tablename__ = "artists"

    artist_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False)
    image_url = Column(String, nullable=True)
    musicbrainz_id = Column(String, unique=True, index=True)

    # Relationships
    tracks = relationship("TrackArtist", back_populates="artist")


class Album(Base):
    __tablename__ = "albums"

    album_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, nullable=False, index=True)
    release_year = Column(Integer, index=True)
    language = Column(String, default="Hindi")
    artwork_url = Column(String, nullable=True)

    # Relationships
    tracks = relationship("Track", back_populates="album")


class Track(Base):
    __tablename__ = "tracks"

    track_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    album_id = Column(String, ForeignKey("albums.album_id"))
    title = Column(String, nullable=False, index=True)
    duration_ms = Column(Integer)
    audio_url = Column(String, nullable=True)
    play_count = Column(Integer, default=0)

    # Relationships
    album = relationship("Album", back_populates="tracks")
    artists = relationship("TrackArtist", back_populates="track")
    moods = relationship("TrackMood", back_populates="track")


# --- JUNCTION TABLES (For Many-to-Many Relationships) ---

class TrackArtist(Base):
    __tablename__ = "track_artists"

    id = Column(Integer, primary_key=True, index=True)
    track_id = Column(String, ForeignKey("tracks.track_id"))
    artist_id = Column(String, ForeignKey("artists.artist_id"))
    role = Column(String, nullable=False) # e.g., "Playback Singer", "Music Director"

    # Relationships
    track = relationship("Track", back_populates="artists")
    artist = relationship("Artist", back_populates="tracks")


class AIMood(Base):
    __tablename__ = "ai_moods"

    mood_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, unique=True, nullable=False) # e.g., "Romantic", "Workout"


class TrackMood(Base):
    __tablename__ = "track_moods"

    id = Column(Integer, primary_key=True, index=True)
    track_id = Column(String, ForeignKey("tracks.track_id"))
    mood_id = Column(String, ForeignKey("ai_moods.mood_id"))
    ai_confidence_score = Column(Float) # A score from 0.0 to 1.0

    # Relationships
    track = relationship("Track", back_populates="moods")