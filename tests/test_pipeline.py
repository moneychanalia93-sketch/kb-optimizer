import json
from unittest.mock import Mock
from src.main import KBOptimizer
from tests.test_scraper import page
from demo import generate_synthetic_data
from src.signals.signal_processor import SignalProcessor


def test_demo_evidence():
    questions, answers = generate_synthetic_data()
    signals = SignalProcessor().process(questions, answers)
    assert len(signals) == 6
    matching = [s for s in signals if s.topic == "timeout:connection timeout"]
    assert matching[0].evidence == ["q8", "q9", "q10"]


def test_pipeline_with_drafts(tmp_path, monkeypatch):
    monkeypatch.setattr("time.sleep", lambda seconds: None)
    answers = Mock()
    answers.json.return_value = {
        "items": [dict(answer_id=121, creation_date=1700000000, body="sample answer")]
    }
    get = Mock(side_effect=[page([10, 20, 30]), answers])
    monkeypatch.setattr("requests.Session.get", get)
    client = Mock()
    monkeypatch.setattr("drafts.draft_generator.OpenAI", client)
    create = client.return_value.chat.completions.create
    message = Mock()
    message.message.content = "Draft text"
    create.return_value.choices = [message]
    monkeypatch.setenv("OPENAI_API_KEY", "offline-test")
    KBOptimizer(str(tmp_path)).run_pipeline(answer_limit=1, generate_drafts=True)
    assert get.call_count == 2
    assert "sample answer" in create.call_args.kwargs["messages"][1]["content"]
    assert "Draft text" in (tmp_path / "drafts/REC-0001.md").read_text()
    assert json.loads((tmp_path / "signals.json").read_text())[0]["evidence"] == [
        "10",
        "20",
        "30",
    ]
    assert (
        json.loads((tmp_path / "recommendations.json").read_text())[0]["action"]
        == "create_new"
    )
    assert "python" in (tmp_path / "recommendations_report.txt").read_text()
