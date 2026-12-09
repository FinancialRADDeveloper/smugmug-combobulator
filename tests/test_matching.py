from photo_offload.matching import Matcher
from photo_offload.models import LocalFile, MatchStatus, RemoteItem


def remote(name, md5="", size=1000):
    return RemoteItem(album="Trips/Skye", filename=name, md5=md5, size=size)


def test_md5_match_wins_even_if_name_differs():
    m = Matcher([remote("IMG_0001.jpg", md5="ABC")])
    r = m.match(LocalFile("C:\\Photos\\renamed.jpg", 1000, "abc"))
    assert r.status is MatchStatus.MD5
    assert r.remote.filename == "IMG_0001.jpg"


def test_name_match_within_size_tolerance():
    m = Matcher([remote("IMG_0002.JPG", md5="zzz", size=1040)])
    r = m.match(LocalFile("C:\\Photos\\img_0002.jpg", 1000, "different"))
    assert r.status is MatchStatus.NAME


def test_name_match_rejected_when_size_too_different():
    m = Matcher([remote("IMG_0003.jpg", md5="zzz", size=5000)])
    r = m.match(LocalFile("/photos/IMG_0003.jpg", 1000, "different"))
    assert r.status is MatchStatus.MISSING


def test_unknown_remote_size_allows_name_match():
    m = Matcher([remote("clip.mp4", size=None)])
    r = m.match(LocalFile("/photos/clip.mp4", 123456, "x"))
    assert r.status is MatchStatus.NAME


def test_missing():
    m = Matcher([])
    assert m.match(LocalFile("/p/a.jpg", 1, "x")).status is MatchStatus.MISSING


def test_local_name_handles_windows_paths():
    assert LocalFile("C:\\a\\b\\c.jpg", 1, "x").name == "c.jpg"
