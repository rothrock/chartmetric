# Setup
## Database
This project uses Postgresql version 18. You can adjust these environment variables:
```
export PG_HOST=localhost
export PG_DATABASE=postgres
export PG_USER=rothrock
export PG_PASSWORD=postgres
```
The user will need appropriate privileges to create a schema and populate it with tables and views.

## Python
This project was built with python@3.10. Set up the virtual env like so:
```
python3.10 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

# Database schema
These objects live in a schema named `chartmetric_jmr`.

![Chartmetric JMR Diagram](chartmetric_jmr.png)

| Object | Description |
|--------|-------------|
| tracks | table of our music tracks from our source json. ~ 1000 titles |
| playlists | table of playlists by day from our source json. 10 playlists over 4 days. 40 rows |
| playlists_tracks | junction table to resolve the many-to-many relationship between playlists and tracks |
| cm_track | import of the cm_track CSV provide as part of the project |
| isrc_match | table to help with finding ISRC codes |
| tracks_v | an enriched view of the tracks table |
| playlists_and_tracks_v | an enriched view of tracks and playlists for use by the dashboard |


## Create CSVs
```
python ./create_csv_files.py
```

## Load CSVs
```
python ./load_csv_files.py playlists
python ./load_csv_files.py tracks
python ./load_csv_files.py playlists_tracks
python ./load_csv_files.py cm_track
```

## Create additional objects
```
psql -h $PG_HOST -d $PG_DATABASE -U $PG_USER -f additional_objects.sql
```

# ISRC matching

The code in chartmetric_jmr.isrc_match makes an effort to reverse-engineer an ISRC code from artist and title.
It uses a bit of string normalization and the levenshtein() fuzzy matching function. Of course, this isn't perfect.
It certainly could benefit from some tuning on a larger corpus. There are a few false positives and multiple matches.

# Handling bad or missing data
I think of bad data and missing data as two different domains.

## Missing data
Here are some thoughts addressing missing data. Every situation is different, so there isn't a single-best approach.

1. Acknowledge the missing data by representing it as NULL.
2. Replace missing data with arbitrary default values.
3. If the data are part of a series, consider filling in missing values using statistics about the series.
For example, if I have a column of house prices and a cell is missing, I could fill it in with the median of the other values.
4. Are the data missing because of transient loss of connection? If so, can we implement retry logic?

## Bad data
The defintion of bad data is really squishy.

Are the data bad because the data type we chose for storage doesn't comport with what we're being offered?
Could we adjust our receiving data type? If not, can we coerce or cast what we received into something "good enough" for our needs?
If we do conversion with loss do we have a way to make sure this understood by our clients?

Similarly, are the data "bad" because they are outside of an expected range or they appear to be outliers?
If so, can we decide to trim or normalize these values if that still fits our needs?

Are the data bad because they don't match the expectations of the client/consumer?
My experience tells me that this is quite common. Maybe we need to improve on how we set expectations?

Are the data bad because we don't know enough about the source/producer of the data and we've accidentally created
"bad data" because we made some non-obvious assumptions? Good lines of communication with producers and consumers would help here.

Are the data bad because the way we capture and model it don't fit new use cases?
Can we find ways to make our data models more flexible?


# Scaling
The challenge ask me to speak to scaling up and out. In either case, I think the idea is to address how we might
process a lot more of the same kind of data.

## Up
Assuming scaling up is meant to deal with a radically larger instance of `youtube_playlist.json` then we could either:
1. Simply run this code with larger resources, or
2. See if there are ways to refactor the code to reduce its time or space complexity depending on whatever we run out of first.

## Out
Assuming this means dealing with a radically larger number of files like `youtube_playlist.json` then we would need to:
1. Run this code in an orchestration system (eg Airflow) that supports concurrency
2. Refactor this code to work correctly when run concurrently. For example, the optimization for checking if records
have already been seen would need to be reworked somehow.



# A NoSQL database to store and display this data on our dashboard

So, this question is a little bit out of my wheelhouse as I'm generally used to BI tools like Looker or Tableau.
To that end, I created an enriched, denormalized view of playlists and tracks (chartmetric_jmr.playlists_and_tracks_v).
This could be read and cached by whatever visualization tool (maybe you're thinking of ClickHouse?).
The vis tool could then adjust the projection and filter the selection as needed.

Here's a sample query we might could use for current_playlists
```
select
    playlist_name,
    playlist_image_url,
    track_title,
    track_image_url,
    position,
    isrc_array as isrc_hits
from chartmetric_jmr.playlists_and_tracks_v
where collection_date = current_collection_date
order by
    playlist_name,
    position;
```


