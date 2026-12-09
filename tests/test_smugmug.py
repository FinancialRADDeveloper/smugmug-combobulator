from photo_offload.smugmug import SmugMugClient


class FakeResponse:
    def __init__(self, status, payload=None):
        self.status_code = status
        self._payload = payload or {}

    def json(self):
        return {"Response": self._payload}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


class FakeSession:
    """Routes URLs to canned responses; each route is a list consumed in order."""

    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def get(self, url, params=None, timeout=None):
        self.calls.append(url)
        for fragment, responses in self.routes.items():
            if fragment in url:
                return responses.pop(0)
        raise AssertionError(f"unexpected url {url}")


def test_inventory_follows_paging_and_maps_fields():
    album = {
        "Name": "Skye",
        "UrlPath": "/Trips/Skye",
        "Uris": {"AlbumImages": {"Uri": "/api/v2/album/X!images"}},
    }
    s = FakeSession({
        "!authuser": [FakeResponse(200, {"User": {"NickName": "alan"}})],
        "!albums": [FakeResponse(200, {"Album": [album]})],
        "/api/v2/album/X!images?start=101": [FakeResponse(200, {
            "AlbumImage": [{"FileName": "b.jpg", "ArchivedMD5": "BB", "ArchivedSize": 2}],
        })],
        "/api/v2/album/X!images": [FakeResponse(200, {
            "AlbumImage": [
                {"FileName": "a.jpg", "ArchivedMD5": "AA", "ArchivedSize": 1, "IsVideo": False}
            ],
            "Pages": {"NextPage": "/api/v2/album/X!images?start=101"},
        })],
    })  # fmt: skip
    items = SmugMugClient(s, sleep=lambda _: None).inventory()
    assert [(i.filename, i.md5, i.album) for i in items] == [
        ("a.jpg", "aa", "/Trips/Skye"),
        ("b.jpg", "bb", "/Trips/Skye"),
    ]


def test_get_retries_on_rate_limit():
    s = FakeSession(
        {
            "!authuser": [
                FakeResponse(429),
                FakeResponse(503),
                FakeResponse(200, {"User": {"NickName": "alan"}}),
            ]
        }
    )
    slept = []
    assert SmugMugClient(s, sleep=slept.append).nickname() == "alan"
    assert slept == [1, 2]
