
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class ColumnStats:
    name: str
    count: int = 0
    total: float = 0.0
    minimum: float | None = None
    maximum: float | None = None

    def add(self, value: float) -> None:
        self.count += 1
        self.total += value
        if self.minimum is None or value < self.minimum:
            self.minimum = value
        if self.maximum is None or value > self.maximum:
            self.maximum = value

    @property
    def average(self) -> float:
        return self.total / self.count if self.count else 0.0


@dataclass
class CsvReportGenerator:
    input_path: Path
    delimiter: str | None = None
    encoding: str = "utf-8-sig"
    rows: list[dict[str, str]] = field(default_factory=list, init=False)
    headers: list[str] = field(default_factory=list, init=False)
    stats: dict[str, ColumnStats] = field(default_factory=dict, init=False)

    def load(self) -> None:
        if not self.input_path.exists():
            raise FileNotFoundError(f"Fayl topilmadi: {self.input_path}")

        with self.input_path.open("r", encoding=self.encoding, newline="") as f:
            sample = f.read(2048)
            f.seek(0)

            delim = self.delimiter
            if delim is None:
                try:
                    dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
                    delim = dialect.delimiter
                except csv.Error:
                    delim = ","

            reader = csv.DictReader(f, delimiter=delim)
            if not reader.fieldnames:
                raise ValueError("CSV faylda sarlavha (header) topilmadi.")

            self.headers = [h.strip() for h in reader.fieldnames]
            self.rows = [
                {k.strip(): (v.strip() if v is not None else "") for k, v in row.items() if k is not None}
                for row in reader
            ]

    @staticmethod
    def _parse_float(value: str) -> float | None:
        if not value:
            return None
        cleaned = value.replace(" ", "").replace(",", ".")
        # Agar "1,000.50" ko'rinishida bo'lsa
        if cleaned.count(".") > 1:
            parts = cleaned.split(".")
            cleaned = "".join(parts[:-1]) + "." + parts[-1]
        try:
            return float(cleaned)
        except ValueError:
            return None

    def analyze(self) -> dict[str, ColumnStats]:
        self.stats = {}
        for col in self.headers:
            col_stat = ColumnStats(name=col)
            for row in self.rows:
                num = self._parse_float(row.get(col, ""))
                if num is not None:
                    col_stat.add(num)
            if col_stat.count > 0:
                self.stats[col] = col_stat
        return self.stats

    def print_summary(self) -> None:
        print(f"Fayl: {self.input_path}")
        print(f"Jami qatorlar: {len(self.rows)}")
        print("-" * 72)
        print(f"{'Ustun':<20} {'Soni':>6} {'Jami':>14} {'O‘rtacha':>14} {'Min':>12} {'Max':>12}")
        print("-" * 72)
        for col, s in self.stats.items():
            print(
                f"{col:<20} {s.count:>6} {s.total:>14.2f} "
                f"{s.average:>14.2f} {s.minimum:>12.2f} {s.maximum:>12.2f}"
            )
        print("-" * 72)

    def export_csv_report(self, output_path: Path) -> None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["ustun", "soni", "jami", "ortacha", "min", "max"])
            for col, s in self.stats.items():
                writer.writerow([
                    col,
                    s.count,
                    round(s.total, 2),
                    round(s.average, 2),
                    round(s.minimum, 2) if s.minimum is not None else "",
                    round(s.maximum, 2) if s.maximum is not None else "",
                ])

    def export_text_report(self, output_path: Path) -> None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            "CSV HISOBOT",
            f"Manba fayl: {self.input_path.name}",
            f"Jami yozuvlar soni: {len(self.rows)}",
            "",
        ]
        for col, s in self.stats.items():
            lines.append(
                f"- {col}: soni={s.count}, jami={s.total:.2f}, "
                f"o'rtacha={s.average:.2f}, min={s.minimum:.2f}, max={s.maximum:.2f}"
            )
        output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def create_sample_csv(path: Path) -> None:
    sample_rows: list[dict[str, Any]] = [
        {"sana": "2026-12-01", "mahsulot": "Daftar", "miqdor": 10, "summa": 150000},
        {"sana": "2026-12-02", "mahsulot": "Ruchka", "miqdor": 25, "summa": 75000},
        {"sana": "2026-12-03", "mahsulot": "Sumka", "miqdor": 4, "summa": 480000},
        {"sana": "2026-12-04", "mahsulot": "Qalam", "miqdor": 15, "summa": 45000},
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["sana", "mahsulot", "miqdor", "summa"])
        writer.writeheader()
        writer.writerows(sample_rows)


if __name__ == "__main__":
    data_file = Path("sales.csv")
    if not data_file.exists():
        create_sample_csv(data_file)

    generator = CsvReportGenerator(data_file)
    generator.load()
    generator.analyze()
    generator.print_summary()

    generator.export_csv_report(Path("reports/summary_report.csv"))
    generator.export_text_report(Path("reports/summary_report.txt"))
    print("Hisobotlar 'reports/' papkasiga saqlandi.")

