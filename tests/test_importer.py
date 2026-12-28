import csv

import pytest

from vigil.importer import import_csv


@pytest.mark.parametrize("rejected", [0, 9, 10, 11, 15])
def test_error_preview_counts_rejections_not_rows(
    tmp_path, capsys, monkeypatch, rejected
):
    monkeypatch.chdir(tmp_path)
    source = tmp_path / "flows.csv"
    source.write_text(
        "Flow Duration,Total Fwd Packets,Total Backward Packets\n"
        + "1,1,0\n" * 12
        + "-1,1,0\n" * rejected
        + "1,1,0\n",
        encoding="utf-8",
    )
    import_csv(str(source))
    lines = capsys.readouterr().out.splitlines()
    examples = [line.split(":")[0] for line in lines if line.startswith("Row ")]
    assert examples == [f"Row {14 + i}" for i in range(min(rejected, 10))]
    assert "Accepted: 13" in lines
    assert f"Rejected: {rejected}" in lines

    (report,) = (tmp_path / "logs").glob("*.csv")
    with report.open(newline="", encoding="utf-8") as file:
        rows = list(csv.reader(file))
    assert rows[0] == ["source", "row_number", "reason"]
    assert rows[1:] == [
        ["flows.csv", str(14 + i), "NEGATIVE_DURATION"] for i in range(rejected)
    ]


def test_report_reasons_and_private_values(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    source = tmp_path / "mixed.csv"
    source.write_text(
        "Flow Duration,Total Fwd Packets,Total Backward Packets\n"
        "-1,1,0\n1, ,0\nprivate_data,1,0\n1,private_data,0\n"
        "NaN,1,0\n1,0,0\n1,1\n1,1,-1\n0,1,0\n",
        encoding="utf-8",
    )
    import_csv(str(source))
    output = capsys.readouterr().out
    assert "private_data" not in output
    assert "Accepted: 1" in output
    assert "Rejected: 8" in output
    (report,) = (tmp_path / "logs").glob("*.csv")
    assert "private_data" not in report.read_text()
    with report.open(newline="", encoding="utf-8") as file:
        assert [row["reason"] for row in csv.DictReader(file)] == [
            "NEGATIVE_DURATION",
            "MISSING_REQUIRED_VALUE",
            "INVALID_DURATION",
            "INVALID_PACKET_COUNT",
            "NON_FINITE_DURATION",
            "NO_PACKETS",
            "MISSING_REQUIRED_COLUMNS",
            "INVALID_PACKET_COUNT",
        ]


def test_generic_mapping(tmp_path, monkeypatch, capsys):
    from vigil.mapping import Mapping

    monkeypatch.chdir(tmp_path)
    source = tmp_path / "seconds.csv"
    source.write_text("back,elapsed,out\n1,1.5,2\n", encoding="utf-8")
    import_csv(str(source), Mapping("elapsed", "s", "out", "back"))
    assert "Accepted: 1" in capsys.readouterr().out
    with pytest.raises(ValueError, match="unit"):
        import_csv(str(source), Mapping("elapsed", "?", "out", "back"))


def test_archive_encoding_and_reports(tmp_path, monkeypatch):
    from zipfile import ZipFile

    from vigil.check_archive import check_archive

    monkeypatch.chdir(tmp_path)
    archive = tmp_path / "fixture.zip"
    header = "Flow Duration,Total Fwd Packets,Total Backward Packets,Label\n"
    with ZipFile(archive, "w") as file:
        file.writestr(
            "test/WebAttacks.csv", (header + "1,2,3,–\n,,,\n").encode("cp1252")
        )
        file.writestr("normal.csv", header + "-1,2,1,x\n")
    summary = check_archive(archive)
    with summary.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert [(r["accepted"], r["missing"], r["negative_duration"]) for r in rows] == [
        ("1", "1", "0"),
        ("0", "0", "1"),
    ]


def test_empty_file(tmp_path):
    source = tmp_path / "empty.csv"
    source.touch()
    with pytest.raises(ValueError, match="header"):
        import_csv(str(source))
