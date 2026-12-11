import datetime as dt

import pandas as pd
import pytest

from rockcheck import traceability as tr

DAY = dt.date(2026, 3, 14)


def test_sample_id_format_and_round_trip():
    sid = tr.make_sample_id("North pit", "SP-07", DAY, 3)
    assert sid == "NORTHP-SP07-20260314-003"
    parsed = tr.parse_sample_id(sid)
    assert parsed == {"site": "NORTHP", "stockpile": "SP07", "date": DAY, "sequence": 3}


def test_ids_are_unique_and_sequential():
    ids = tr.make_sample_ids("A", "B", 5, DAY)
    assert len(set(ids)) == 5
    assert ids[0].endswith("-001") and ids[-1].endswith("-005")


def test_bad_ids_rejected():
    with pytest.raises(ValueError):
        tr.make_sample_id("!!!", "B", DAY)
    with pytest.raises(ValueError):
        tr.make_sample_id("A", "B", DAY, 0)
    with pytest.raises(ValueError):
        tr.parse_sample_id("not-an-id")


def test_custody_flow_in_order_and_csv(tmp_path):
    sid = tr.make_sample_id("A", "B", DAY)
    coc = tr.ChainOfCustody()
    for stage in tr.STAGES:
        coc.add_event(sid, stage, location="x", handled_by="tester", timestamp=dt.datetime(2026, 3, 14, 9, 0))
    assert coc.last_stage(sid) == "field batch"
    status = coc.status_table()
    assert bool(status["complete"].iloc[0]) is True
    path = tmp_path / "coc.csv"
    coc.to_csv(str(path))
    back = pd.read_csv(path)
    assert list(back.columns) == tr.CUSTODY_COLUMNS
    assert list(back["stage"]) == tr.STAGES
    assert tr.ChainOfCustody.from_frame(back).last_stage(sid) == "field batch"


def test_custody_rejects_skipped_or_unknown_stage():
    sid = tr.make_sample_id("A", "B", DAY)
    coc = tr.ChainOfCustody()
    with pytest.raises(ValueError):
        coc.add_event(sid, "lab")  # must start at stockpile
    coc.add_event(sid, "stockpile")
    with pytest.raises(ValueError):
        coc.add_event(sid, "result")  # skips sample and lab
    with pytest.raises(ValueError):
        coc.add_event(sid, "teleport")


def test_qr_labels_png_and_pdf(tmp_path):
    ids = tr.make_sample_ids("A", "B", 25, DAY)
    png = tr.label_sheet_png(ids, str(tmp_path / "labels.png"))
    pdf = tr.label_sheet_pdf(ids, str(tmp_path / "labels.pdf"))
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert pdf[:4] == b"%PDF"
    assert len(tr.label_sheet(ids)) == 2  # 21 labels per sheet
    assert (tmp_path / "labels.pdf").stat().st_size > 1000
