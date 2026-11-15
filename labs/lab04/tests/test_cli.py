from labs.lab04 import main


def test_main_invalid_cve(capsys):
    # Неправильний формат CVE
    assert main.main(["--cve", "INVALID-CVE"]) == 2
    captured = capsys.readouterr()
    assert "неправильний формат" in captured.err.lower()


def test_main_local_file(monkeypatch, tmp_path, capsys):
    # Створюємо тимчасовий правильний JSON
    json_path = tmp_path / "test.json"
    json_path.write_text('{"vulnerabilities": []}', encoding="utf-8")

    assert main.main(["--cve", "CVE-2099-10001", "--input", str(json_path)]) == 0
    captured = capsys.readouterr()
    assert "not_found" in captured.out
