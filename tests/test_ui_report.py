"""UI tests run with explicit SYNTHETIC SOFTWARE FIXTURE mode only."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

from cncdt.evaluation import evaluate
from cncdt.report import render_report

ROOT = Path(__file__).parents[1]


def test_ui_missing_data_has_actions_not_fake_metrics(tmp_path, monkeypatch):
    monkeypatch.setenv("CNC_DT_PREPARED", str(tmp_path/"missing"))
    monkeypatch.setenv("CNC_DT_RUN_DIR", str(tmp_path/"missing-run"))
    monkeypatch.delenv("CNC_DT_SOFTWARE_TEST", raising=False)
    app = AppTest.from_file(str(ROOT/"app.py"), default_timeout=20).run()
    assert not app.exception
    assert any("Chưa có dữ liệu/mô hình hợp lệ" in error.value for error in app.error)
    assert not app.metric
    assert any("scripts/cnc.py download" in code.value for code in app.code)


def test_ui_steps_warmup_metrics_and_reset(trained_fixture, monkeypatch):
    prepared, run = trained_fixture
    evaluate(prepared, run, fixture=True)
    monkeypatch.setenv("CNC_DT_PREPARED", str(prepared))
    monkeypatch.setenv("CNC_DT_RUN_DIR", str(run))
    monkeypatch.setenv("CNC_DT_SOFTWARE_TEST", "1")
    app = AppTest.from_file(str(ROOT/"app.py"), default_timeout=20).run()
    assert not app.exception
    assert any("TỔNG HỢP" in item.value for item in app.warning)
    for _ in range(9):
        app.button[2].click().run()
        assert not app.exception
    assert app.session_state["index"] == 9
    assert app.session_state["twin"].state.estimated_wear_um is None
    app.button[2].click().run()
    assert not app.exception
    assert app.session_state["twin"].state.estimated_wear_um is not None
    assert app.session_state["index"] == 10
    assert len(app.session_state["rows"]) == 10  # no unseen reference/prediction rows
    assert app.metric[2].value != "—"
    old_run = app.session_state["twin"].run_id
    app.button[3].click().run()
    assert app.session_state["index"] == 0 and not app.session_state["rows"]
    assert app.session_state["twin"].run_id != old_run
    app.selectbox[1].set_value("c1").run()
    assert app.session_state["twin"].state.cutter_id == "c1"
    assert not app.session_state["rows"]


def test_report_never_presents_fixture_metrics_as_real(tmp_path, trained_fixture):
    prepared, run = trained_fixture
    evaluate(prepared, run, fixture=True)
    output = render_report(tmp_path/"report.html", run)
    text = output.read_text()
    assert "Chưa có kết quả thực nghiệm PHM" in text
    assert "<table>" not in text
    assert "Không kết nối hoặc điều khiển máy CNC thật" in text


def test_report_refuses_stale_prediction_artifact(tmp_path, trained_fixture):
    import pytest
    prepared, run = trained_fixture
    evaluate(prepared, run, fixture=True)
    with (run/"evaluation/predictions.csv").open("a") as stream:
        stream.write("tampered result")
    with pytest.raises(ValueError, match="artifact"):
        render_report(tmp_path/"must-not-render.html", run)
    assert not (tmp_path/"must-not-render.html").exists()
