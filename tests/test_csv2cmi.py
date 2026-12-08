import runpy
import sys
from pathlib import Path
from xml.etree.ElementTree import parse

import pytest


@pytest.fixture
def csv_file() -> Path:
    csv_path = Path(__file__).parent / "data" / "test.csv"
    return csv_path


@pytest.fixture
def temp_output_file(tmp_path: Path) -> Path:
    return tmp_path / "output.xml"


def test_cli_conversion(csv_file: Path, temp_output_file: Path, monkeypatch: pytest.MonkeyPatch):
    # Simulate CLI call
    sys_argv = ["csv2cmi.py", str(csv_file), "-o", str(temp_output_file)]
    monkeypatch.setattr(sys, "argv", sys_argv)
    runpy.run_module("csv2cmi", run_name="__main__")
    assert temp_output_file.exists()
    # Check XML root
    tree = parse(temp_output_file)
    root = tree.getroot()
    assert root.tag == "{http://www.tei-c.org/ns/1.0}TEI"


def test_missing_file(monkeypatch: pytest.MonkeyPatch):
    sys_argv = ["csv2cmi.py", "nonexistent.csv"]
    monkeypatch.setattr(sys, "argv", sys_argv)
    with pytest.raises(SystemExit):
        runpy.run_module("csv2cmi", run_name="__main__")


def test_cert_for_persons_and_places(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    csv_input = tmp_path / "cert.csv"
    csv_input.write_text(
        "sender,senderPlace,addressee,addresseePlace,edition\n"
        '"Max Mustermann?",Berlin?,"[Erika Mustermann?]","[Leipzig?]",Test Edition\n',
        encoding="utf-8",
    )
    output_file = tmp_path / "cert.xml"
    monkeypatch.setattr(sys, "argv", ["csv2cmi.py", str(csv_input), "-o", str(output_file)])
    runpy.run_module("csv2cmi", run_name="__main__")

    ns = {"tei": "http://www.tei-c.org/ns/1.0"}
    root = parse(output_file).getroot()
    sent_person = root.find(".//tei:correspAction[@type='sent']/tei:persName", ns)
    sent_place = root.find(".//tei:correspAction[@type='sent']/tei:placeName", ns)
    recv_person = root.find(".//tei:correspAction[@type='received']/tei:persName", ns)
    recv_place = root.find(".//tei:correspAction[@type='received']/tei:placeName", ns)

    assert sent_person is not None
    assert sent_person.text == "Max Mustermann"
    assert sent_person.attrib.get("cert") == "low"
    assert "evidence" not in sent_person.attrib

    assert sent_place is not None
    assert sent_place.text == "Berlin"
    assert sent_place.attrib.get("cert") == "low"
    assert "evidence" not in sent_place.attrib

    assert recv_person is not None
    assert recv_person.text == "Erika Mustermann"
    assert recv_person.attrib.get("evidence") == "conjecture"
    assert recv_person.attrib.get("cert") == "low"

    assert recv_place is not None
    assert recv_place.text == "Leipzig"
    assert recv_place.attrib.get("evidence") == "conjecture"
    assert recv_place.attrib.get("cert") == "low"
