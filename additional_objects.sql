-- additional sql
-- Objects used for enrichment and dashboard display

-- get the levenshtein function
create extension fuzzystrmatch;

-- use fuzzy matching to try to improve isrc matching.
drop table if exists chartmetric_jmr.isrc_match cascade;
create table chartmetric_jmr.isrc_match as (
with cross_join as (
    select
        tr.track_id,
        tr.track_title as track_title,
        cm.track as cm_track_title,
        tr.artist_name as artist_name,
        cm.artist as cm_artist_name,
        lower(tr.track_title) as lower_track_title,
        lower(cm.track) as lower_cm_track_title,
        lower(tr.artist_name) as lower_artist_name,
        lower(cm.artist) as lower_cm_artist_name,
        cm.isrc as isrc
    from
        chartmetric_jmr.tracks tr
        cross join chartmetric_jmr.cm_track cm),
levved as (
    select *,
        levenshtein(lower_track_title, lower_cm_track_title) as lev_title,
        levenshtein(lower_artist_name, lower_cm_artist_name) as lev_artist_name
from cross_join)
select
    *
from levved
where lev_title < 2 and lev_artist_name < 2);

-- enriched view of tracks
drop view if exists chartmetric_jmr.tracks_v cascade;
create view chartmetric_jmr.tracks_v
as
    select
        *,
        coalesce(track_title, title) as effective_title
from chartmetric_jmr.tracks;

-- production view recombining playlists and tracks via playlists_tracks
drop view if exists chartmetric_jmr.playlists_and_tracks_v cascade;
create view chartmetric_jmr.playlists_and_tracks_v as (
select
    pl.channel_id,
    pl.playlist_key,
    pl.playlist_id,
    pl.collection_date,
    pl.playlist_name,
    pl.artwork_url as playlist_image_url,
    tr.track_id,
    tr.effective_title as track_title,
    tr.artist_name,
    tr.image_url as track_image_url,
    pltr.position + 1 as position,
    pl.num_videos,
    pltr.views,
    max(pl.collection_date) over (partition by pl.playlist_id) as current_collection_date,
    array_agg(isrc.isrc order by isrc.isrc) as isrc_array
from chartmetric_jmr.playlists as pl
inner join chartmetric_jmr.playlists_tracks as pltr on pl.playlist_key = pltr.playlist_key
inner join chartmetric_jmr.tracks_v as tr on pltr.track_id = tr.track_id
left join chartmetric_jmr.isrc_match as isrc on tr.track_id = isrc.track_id
group by
    pl.channel_id,
    pl.playlist_key,
    pl.playlist_id,
    pl.collection_date,
    pl.playlist_name,
    pl.artwork_url,
    tr.track_id,
    tr.effective_title,
    tr.artist_name,
    tr.image_url,
    pltr.position,
    pl.num_videos,
    pltr.views
);
