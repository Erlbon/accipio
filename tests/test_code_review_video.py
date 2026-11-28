"""Code review of 2026-11-28: the cards about video downloads, with test_video's stand-in engines (cards 122, 127)."""
import os

from tests.test_video import PLAYLIST, serve_list, world  # noqa: F401  (world is a fixture)


def test_122_the_add_boxs_folder_is_kept_while_a_playlist_waits_for_its_yes(world, tmp_path):
    q, direct, videos, prober, vprober, base, rule_list = world
    serve_list(vprober)
    mine = str(tmp_path / "Mine")
    row_id = q.add(PLAYLIST, folder=mine)
    assert q.store.get(row_id).folder == os.path.normpath(mine)
    q.answer_playlist(row_id, take_all=True)
    rows = q.rows()
    assert len(rows) == 3 and all(r.folder == os.path.normpath(mine) and r.pinned for r in rows)


def test_127_removing_an_unfinished_video_deletes_ytdlps_parts_after_a_restart(world, tmp_path):
    q, direct, videos, prober, vprober, base, rule_list = world
    folder = tmp_path / "Video"
    folder.mkdir()
    row_id = q.store.add("https://www.youtube.com/watch?v=x", state="paused", source="video")
    q.store.update(row_id, folder=str(folder), filename="Title.mp4", gid="")
    left = ["Title.f137.mp4", "Title.f251.webm.part", "Title.f251.webm.ytdl", "Title.mp4.part",
            "Title.mp4.part-Frag3.part", "Title.temp.mp4"]
    kept = ["Title.final.mp4", "Title (1).mp4.part", "Other.mp4.part", "Title.mp4", "notes.txt"]
    for name in left + kept:
        (folder / name).write_bytes(b"x")
    q.remove(row_id)
    assert sorted(os.listdir(folder)) == sorted(kept)
