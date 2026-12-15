from unittest.mock import Mock
import pytest
import requests
from src.scraper.forum_scraper import StackOverflowScraper


def page(ids, more=False, **extra):
    response = Mock()
    response.json.return_value = dict(
        items=[
            dict(
                question_id=i,
                title=f"topic {i}",
                creation_date=1700000000,
                link=str(i),
                tags=["python"],
                answer_count=1,
            )
            for i in ids
        ],
        has_more=more,
        **extra,
    )
    return response


def test_pagination(monkeypatch):
    sleep = Mock()
    monkeypatch.setattr("time.sleep", sleep)
    api = StackOverflowScraper()
    api.session.get = Mock(
        side_effect=[page([10, 11], True, backoff=4), page([11, 12, 13])]
    )
    assert [q.post_id for q in api.scrape_questions(limit=3)] == ["10", "11", "12"]
    assert [c.kwargs["params"]["page"] for c in api.session.get.call_args_list] == [
        1,
        2,
    ]
    assert sleep.call_args_list[0].args == (4,)


def test_empty_page():
    api = StackOverflowScraper()
    api.rate_limit_delay = 0
    api.session.get = Mock(return_value=page([]))
    assert api.scrape_questions() == []


@pytest.mark.parametrize(
    "failure", [requests.Timeout(), requests.HTTPError(), ValueError()]
)
def test_request_failure(failure):
    api = StackOverflowScraper()
    api.session.get = Mock(side_effect=failure)
    with pytest.raises(RuntimeError, match="page 1"):
        api.scrape_questions()


def test_quota():
    api = StackOverflowScraper()
    api.rate_limit_delay = 0
    api.session.get = Mock(return_value=page([1], True, quota_remaining=0))
    with pytest.raises(RuntimeError, match="quota"):
        api.scrape_questions()
