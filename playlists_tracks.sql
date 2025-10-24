create table chartmetric_jmr.playlists_tracks (
    playlist_track_key varchar(32) primary key,
    playlist_key varchar(32) not null,
    playlist_id varchar(255) not null,
    track_id varchar(255) not null,
    position integer,
	views bigint,
    collection_date date,
    foreign key (playlist_key) references chartmetric_jmr.playlists(playlist_key),
    foreign key (track_id) references chartmetric_jmr.tracks(track_id)
);
