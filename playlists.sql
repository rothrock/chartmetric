create table chartmetric_jmr.playlists (
    playlist_key varchar(32) primary key,
    playlist_id varchar(255) not null,
    playlist_name text,
    artwork_url text,
    channel_id varchar(255),
    num_videos integer,
    collection_date date,
    collection_timestamp timestamp
);
