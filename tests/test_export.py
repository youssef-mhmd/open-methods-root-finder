import csv
import re

from matplotlib.figure import Figure

from methods_root_finder.core.newton import newton
from methods_root_finder.core.parser import parse_function
from methods_root_finder.core.secant import secant
from methods_root_finder.utils.export import CSV_COLUMNS, save_plot, write_csv, write_report

CUBIC = parse_function("x**3 - 2*x - 5")


def read(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def test_csv_holds_every_iteration_at_full_precision(tmp_path):
    result = newton(CUBIC, 2.0)
    path = tmp_path / "newton.csv"
    write_csv([result], path)
    rows = read(path)
    assert len(rows) == len(result.iterations)
    first, it = rows[0], result.iterations[0]
    assert first["Method"] == "Newton-Raphson"
    assert int(first["i"]) == it.i
    assert float(first["x(i)"]) == it.x
    assert float(first["f'(x(i))"]) == it.dfx
    assert float(first["Error (%)"]) == it.error
    assert first["x(i-1)"] == "" and first["f(x(i-1))"] == ""  # Secant-only columns


def test_csv_header_covers_both_methods(tmp_path):
    path = tmp_path / "both.csv"
    write_csv([newton(CUBIC, 2.0), secant(CUBIC, 2.0, 3.0)], path)
    with open(path, newline="", encoding="utf-8") as fh:
        header = next(csv.reader(fh))
    assert tuple(header) == CSV_COLUMNS
    methods = {row["Method"] for row in read(path)}
    assert methods == {"Newton-Raphson", "Secant"}
    secant_row = next(r for r in read(path) if r["Method"] == "Secant")
    assert secant_row["f'(x(i))"] == ""
    assert float(secant_row["x(i-1)"]) == 2.0


def test_undefined_error_is_an_empty_cell(tmp_path):
    path = tmp_path / "zero.csv"
    write_csv([newton(parse_function("x"), 1.0)], path)
    assert read(path)[0]["Error (%)"] == ""


def test_report_is_a_multi_page_pdf(tmp_path):
    fig = Figure()
    fig.add_subplot().plot([0, 1], [0, 1])
    results = [newton(CUBIC, 2.0), secant(CUBIC, 2.0, 3.0)]
    path = tmp_path / "report.pdf"
    write_report(path, ["f(x) = x**3 - 2*x - 5", "x0 = 2"], results, [fig], decimals=6)
    data = path.read_bytes()
    assert data[:5] == b"%PDF-"
    # summary page + discussion page + 1 figure + one table page per method
    assert len(re.findall(rb"/Type\s*/Page(?!s)", data)) == 5


def test_save_plot_writes_png(tmp_path):
    fig = Figure()
    fig.add_subplot().plot([0, 1], [0, 1])
    path = tmp_path / "plot.png"
    save_plot(fig, path)
    assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
