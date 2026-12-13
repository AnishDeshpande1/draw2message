from PIL import Image, ImageDraw

from d2m import cli, layout


def test_resolve_cols_presets_and_width():
    parse = cli.build_parser().parse_args
    assert cli.resolve_cols(parse(["convert", "x.png"])) == layout.PRESETS["laptop"]
    assert cli.resolve_cols(parse(["convert", "x.png", "--mobile"])) == layout.PRESETS["mobile"]
    assert cli.resolve_cols(parse(["convert", "x.png", "--width", "40"])) == 40


def test_convert_saves_to_given_path(tmp_path, capsys):
    src = tmp_path / "x.png"
    img = Image.new("RGB", (100, 100), "white")
    ImageDraw.Draw(img).line((10, 10, 90, 90), fill="black", width=5)
    img.save(src)
    out = tmp_path / "x.txt"
    assert cli.main(["convert", str(src), "--mobile", "-o", str(out)]) == 0
    assert out.read_text(encoding="utf-8").strip() == capsys.readouterr().out.strip()


def test_convert_blank_image_fails(tmp_path):
    src = tmp_path / "blank.png"
    Image.new("RGB", (50, 50), "white").save(src)
    assert cli.main(["convert", str(src), "-o", str(tmp_path / "b.txt")]) == 1
    assert not (tmp_path / "b.txt").exists()


def test_calibrate_lines_is_fenced(capsys):
    cli.main(["calibrate", "--style", "lines", "--width", "10"])
    assert capsys.readouterr().out.splitlines() == ["```", "##### 5", "########## 10", "```"]
