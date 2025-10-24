import csv
import hashlib
import json


def write_to_csv(filename, data, fieldnames=None):
    """Write a list of dictionaries to a CSV file."""
    if not data:
        print(f"No data to write for {filename}")
        return

    if fieldnames is None:
        # Get fieldnames from the first record
        fieldnames = list(data[0].keys())

    with open(filename, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)

    print(f"Wrote {len(data)} records to {filename}")


def md5_key(*args):
    """
    Generate an MD5 hash from multiple arguments.
    """
    key_string = "".join(str(arg) for arg in args)
    return hashlib.md5(key_string.encode()).hexdigest()


def create_fingerprint(item, *field_names):
    """
    Create a fingerprint (MD5 hash) from specified fields in an item dictionary.

    Args:
        item: Dictionary containing the data
        *field_names: Variable number of field names to include in the fingerprint

    Returns:
        MD5 hash string of the concatenated field values
    """
    values = [item.get(field, None) for field in field_names]
    return md5_key(*values)


def add_fingerprint(fingerprint_dict, key, idx, fingerprint):
    """
    Add a fingerprint to a dictionary with idx tracking.

    Args:
        fingerprint_dict: Dictionary to store fingerprints
        key: The key to use in the dictionary (e.g., playlist_id)
        idx: The index of the source record
        fingerprint: The fingerprint hash to store
    """
    if key not in fingerprint_dict:
        fingerprint_dict[key] = {"idx_list": [idx], "fingerprint_list": [fingerprint]}
    else:
        v = fingerprint_dict[key]
        if fingerprint not in v["fingerprint_list"]:
            v["idx_list"].append(idx)
            v["fingerprint_list"].append(fingerprint)


# Filter and write fingerprints with multiple values
def write_fingerprint_dups(fingerprint_dict, filename, key_name):
    """
    Write out fingerprints to CSV for keys with multiple fingerprints.

    Args:
        fingerprint_dict: Dictionary with keys mapping to lists of fingerprint records
        filename: Output CSV filename
        key_name: Name of the key column (e.g., 'playlist_id', 'track_id')
    """
    rows = []
    for key, fingerprint_tbl in fingerprint_dict.items():
        idx_list = fingerprint_tbl["idx_list"]
        fp_list = fingerprint_tbl["fingerprint_list"]
        if len(fp_list) > 1:
            for idx, fingerprint in zip(idx_list, fp_list):
                rows.append({key_name: key, "idx": idx, "fingerprint": fingerprint})

    if rows:
        write_to_csv(filename, rows, fieldnames=[key_name, "idx", "fingerprint"])
    else:
        print(f"No fingerprint dups found for {filename}")

def create_csv_files():
    with open("youtube_playlist.json", "r") as json_file:
        data = json.load(json_file)

    playlists = []
    playlists_tracks = []
    tracks = []

    # Track unique keys to avoid duplicates
    seen_playlist_keys = set()
    seen_track_keys = set()
    seen_playlist_track_keys = set()

    # Fingerprint dictionaries.
    # These help detect metadata changes to playlists and tracks
    playlist_fingerprints = {}
    track_fingerprints = {}

    for idx, item in enumerate(data):
        # Extract date part from timestamp
        timestp = item.get("timestp", None)
        collection_date = timestp.split("T")[0] if timestp else None

        playlist_id = item.get("playlist_id", None)
        playlist_key = md5_key(playlist_id, collection_date)

        track_id = item.get("video_id", None)
        playlist_track_key = md5_key(playlist_id, collection_date, track_id)

        playlist_fingerprint = create_fingerprint(
            item, "playlist_name", "artwork_url", "channel_id"
        )
        add_fingerprint(playlist_fingerprints, playlist_id, idx, playlist_fingerprint)

        track_fingerprint = create_fingerprint(
            item, "title", "artist_name", "image_url", "track_title"
        )
        add_fingerprint(track_fingerprints, track_id, idx, track_fingerprint)

        playlist = {
            "playlist_key": playlist_key,  # unique key
            "playlist_id": item.get("playlist_id", None),
            "playlist_name": item.get("playlist_name", None),
            "artwork_url": item.get("artwork_url", None),
            "channel_id": item.get("channel_id", None),
            "num_videos": item.get("num_videos", None),
            "collection_date": collection_date,
            "collection_timestamp": item.get("timestp", None),
        }

        track = {
            "track_id": item.get("video_id", None),  # unique key
            "title": item.get("title", None),
            "artist_name": item.get("artist_name", None),
            "image_url": item.get("image_url", None),
            "track_title": item.get("track_title", None),
        }

        playlist_track = {
            "playlist_track_key": playlist_track_key,  # unique key
            "playlist_key": playlist_key,
            "playlist_id": item.get("playlist_id", None),
            "track_id": item.get("video_id", None),
            "position": item.get("position", None),
            "views": item.get("views", None),
            "collection_date": collection_date,
        }

        # Only append if a unique key doesn't already exist.

        if playlist_key and playlist_key not in seen_playlist_keys:
            playlists.append(playlist)
            seen_playlist_keys.add(playlist_key)

        if track_id and track_id not in seen_track_keys:
            tracks.append(track)
            seen_track_keys.add(track_id)

        if playlist_track_key and playlist_track_key not in seen_playlist_track_keys:
            playlists_tracks.append(playlist_track)
            seen_playlist_track_keys.add(playlist_track_key)


    # Write our CSV files
    write_to_csv("playlists.csv", playlists)
    write_to_csv("tracks.csv", tracks)
    write_to_csv("playlists_tracks.csv", playlists_tracks)


    write_fingerprint_dups(
        playlist_fingerprints, "playlist_fingerprint_dups.csv", "playlist_id"
    )
    write_fingerprint_dups(track_fingerprints, "track_fingerprint_dups.csv", "track_id")


if __name__ == "__main__":
    create_csv_files()
