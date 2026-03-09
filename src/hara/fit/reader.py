"""FIT file reader."""

from datetime import datetime
from garmin_fit_sdk import Decoder, Stream
from hara.models import Activity


def read_fit_file(file_path: str) -> Activity | None:
    """Read activity data from FIT file."""
    try:
        stream = Stream.from_file(file_path)
        decoder = Decoder(stream)
        messages, errors = decoder.read()

        if errors:
            return None

        # Extract session data
        session = next((m for m in messages.get("session_mesgs", [])), None)
        if not session:
            return None

        record = next((m for m in messages.get("record_mesgs", [])), None)
        start_time = datetime.fromtimestamp(record.get("timestamp")) if record else datetime.now()

        return Activity(
            athlete_id=1,
            external_id=f"fit_{int(start_time.timestamp())}",
            date=start_time.date(),
            start_time=start_time,
            distance_meters=int(session.get("total_distance", 0)),
            duration_seconds=int(session.get("total_timer_time", 0)),
            avg_pace_mps=session.get("total_distance", 0) / max(session.get("total_timer_time", 1), 1),
            avg_hr=session.get("avg_heart_rate"),
            max_hr=session.get("max_heart_rate"),
            elevation_gain_meters=int(session.get("total_ascent", 0)),
        )
    except Exception:
        return None
