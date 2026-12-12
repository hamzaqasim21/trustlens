"""The RapidAPI wrapper must survive the provider's occasional odd replies."""
import pytest
import requests

import data_ingestion as di


class FakeResponse:
    def __init__(self, body, status=200):
        self._body, self.status_code = body, status

    def json(self):
        return self._body


def _script(monkeypatch, outcomes):
    calls = []

    def fake_post(*a, **k):
        calls.append(1)
        o = outcomes[min(len(calls) - 1, len(outcomes) - 1)]
        if isinstance(o, Exception):
            raise o
        return o

    monkeypatch.setattr(di.requests, "post", fake_post)
    return calls


def test_list_reply_is_retried_once_then_works(monkeypatch):
    calls = _script(monkeypatch, [FakeResponse([]), FakeResponse({"posts": []})])
    r = di._post_with_retry("u", {}, {}, 5, "Instagram posts API")
    assert r.json() == {"posts": []} and len(calls) == 2


def test_list_reply_twice_gives_a_clear_error_not_a_crash(monkeypatch):
    _script(monkeypatch, [FakeResponse([]), FakeResponse([])])
    with pytest.raises(Exception, match="unexpected reply"):
        di._post_with_retry("u", {}, {}, 5, "Instagram posts API")


def test_connection_reset_is_retried(monkeypatch):
    calls = _script(monkeypatch, [requests.exceptions.ConnectionError("reset"), FakeResponse({"ok": 1})])
    assert di._post_with_retry("u", {}, {}, 5, "x").json() == {"ok": 1} and len(calls) == 2


def test_missing_account_reply_is_not_retried(monkeypatch):
    calls = _script(monkeypatch, [FakeResponse({"error": "does not exist"})])
    di._post_with_retry("u", {}, {}, 5, "x")
    assert len(calls) == 1


# --------------------------------------------------------------------------- #
# The provider being rate-limited by Instagram ("429 Too Many Requests")
# --------------------------------------------------------------------------- #
BUSY = {"error": "Profile data not found. Received 429 Too Many Requests."}
PROFILE = {"username": "leomessi", "follower_count": 517793028, "following_count": 300,
           "media_count": 1300, "biography": "", "full_name": "Leo Messi", "is_verified": True}


@pytest.fixture
def no_wait(monkeypatch):
    monkeypatch.setattr(di, "BUSY_WAITS", (0, 0))
    monkeypatch.setattr(di.time, "sleep", lambda s: None)


def test_busy_provider_is_retried_and_the_profile_loads(monkeypatch, no_wait):
    calls = _script(monkeypatch, [FakeResponse(BUSY), FakeResponse(BUSY), FakeResponse(PROFILE)])
    assert di.fetch_instagram_profile("leomessi")["followers"] == 517793028
    assert len(calls) == 3


def test_still_busy_after_retries_says_so_clearly(monkeypatch, no_wait):
    _script(monkeypatch, [FakeResponse(BUSY)])
    with pytest.raises(Exception, match="too many requests") as e:
        di.fetch_instagram_profile("leomessi")
    assert not isinstance(e.value, di.ProfileNotFoundError)    # not "check the spelling"


def test_account_that_does_not_exist_is_not_retried(monkeypatch, no_wait):
    calls = _script(monkeypatch, [FakeResponse({"error": "Invalid or missing username or user does not exist on Instagram"})])
    with pytest.raises(di.ProfileNotFoundError):
        di.fetch_instagram_profile("nobody_here_123")
    assert len(calls) == 1


def test_posts_error_is_reported_not_read_as_zero_posts(monkeypatch, no_wait):
    _script(monkeypatch, [FakeResponse(BUSY)])
    with pytest.raises(Exception, match="too many requests"):
        di.fetch_engagement_data("leomessi")


def test_private_or_empty_account_still_reads_as_no_posts(monkeypatch, no_wait):
    _script(monkeypatch, [FakeResponse({"posts": [], "pagination_token": None})])
    e = di.fetch_engagement_data("private.person")
    assert e["posts_analyzed"] == 0 and e["reel_media"] == []


# --------------------------------------------------------------------------- #
# RapidAPI monthly quota used up (real reply, 2026-12-09)
# --------------------------------------------------------------------------- #
class _Reply:
    def __init__(self, status, body, headers=None):
        self.status_code, self._body, self.headers = status, body, headers or {}

    def json(self):
        return self._body


QUOTA_REPLY = {"message": "You have exceeded the MONTHLY quota for Requests on your current plan, BASIC."}


def test_quota_used_up_gives_a_plain_message_not_status_429(monkeypatch):
    monkeypatch.setattr(di, "_quota_out_until", 0.0)
    calls = []

    def fake_post(*a, **k):
        calls.append(1)
        return _Reply(429, QUOTA_REPLY, {"X-RateLimit-Requests-Reset": str(3 * 86400)})
    monkeypatch.setattr(di.requests, "post", fake_post)
    with pytest.raises(di.QuotaExceededError) as e:
        di.fetch_instagram_profile("someone")
    assert "monthly request limit is used up" in str(e.value) and "3 days" in str(e.value)
    assert "429" not in str(e.value)
    # Later calls fail at once, without asking RapidAPI again.
    with pytest.raises(di.QuotaExceededError):
        di.fetch_engagement_data("someone")
    assert len(calls) == 1


def test_media_not_found_reply_is_not_retried(monkeypatch):
    """Each answered request is charged; the provider's 'Media data not found'
    reply used to be asked twice per reel."""
    monkeypatch.setattr(di, "_quota_out_until", 0.0)
    calls = []

    def fake_get(*a, **k):
        calls.append(1)
        return _Reply(200, {"error": "Media data not found. Try again later."})
    monkeypatch.setattr(di.requests, "get", fake_get)
    with pytest.raises(Exception) as e:
        di.fetch_media_data("ABCdef123")
    assert "Media data not found" in str(e.value)
    assert len(calls) == 1


def test_plain_429_is_waited_out_not_a_failed_scan(monkeypatch, no_wait):
    """Seen live 2026-12-12: one posts request got HTTP 429 right after the plan
    upgrade, the next worked. A refused request isn't charged, so ask again."""
    monkeypatch.setattr(di, "_quota_out_until", 0.0)
    calls = _script(monkeypatch, [_Reply(429, {"message": "Too many requests"}), FakeResponse(PROFILE)])
    assert di.fetch_instagram_profile("leomessi")["followers"] == 517793028
    assert len(calls) == 2


def test_quota_block_is_rechecked_within_minutes_not_days(monkeypatch):
    """After an upgrade the backend must not stay blocked until a restart."""
    monkeypatch.setattr(di, "_quota_out_until", 0.0)
    monkeypatch.setattr(di.requests, "post", lambda *a, **k: _Reply(
        429, QUOTA_REPLY, {"X-RateLimit-Requests-Reset": str(3 * 86400)}))
    with pytest.raises(di.QuotaExceededError):
        di.fetch_instagram_profile("someone")
    assert di._quota_out_until - di.time.time() <= di.QUOTA_RECHECK_SECONDS + 1
    with pytest.raises(di.QuotaExceededError) as e:   # message still tells the real reset
        di.fetch_engagement_data("someone")
    assert "3 days" in str(e.value)


def test_provider_error_list_is_waited_out_and_the_profile_loads(monkeypatch, no_wait):
    """Live 2026-12-12: ["Some error occurred. Please try again later."] failed 3
    of 14 scans (@imrankhan.pti, @virat.kohli, @selenagomez); a moment later the
    same request worked. Now it waits and asks again instead of failing."""
    hiccup = FakeResponse(["Some error occurred. Please try again later."])
    calls = _script(monkeypatch, [hiccup, hiccup, FakeResponse(PROFILE)])
    assert di.fetch_instagram_profile("leomessi")["followers"] == 517793028
    assert len(calls) == 3


def test_provider_error_that_never_clears_still_gives_a_clear_message(monkeypatch, no_wait):
    _script(monkeypatch, [FakeResponse(["Some error occurred. Please try again later."])])
    with pytest.raises(Exception, match="temporary problem on their side"):
        di.fetch_instagram_profile("leomessi")
