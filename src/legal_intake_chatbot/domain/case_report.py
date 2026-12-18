"""What the consumer has told so far. The code, not the model, knows when it is complete."""

import re
from dataclasses import dataclass, fields
from datetime import date
from typing import Self

BRAZILIAN_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")


@dataclass(frozen=True)
class CaseReport:
    what_happened: str = ""
    company: str = ""
    when: str = ""

    def missing_details(self) -> tuple[str, ...]:
        return tuple(field.name for field in fields(self) if not getattr(self, field.name).strip())

    def updated_with(self, new_details: Self) -> "CaseReport":
        """Blank details are ones not told yet, so they never erase a known one."""
        return CaseReport(
            what_happened=new_details.what_happened.strip() or self.what_happened,
            company=new_details.company.strip() or self.company,
            when=new_details.when.strip() or self.when,
        )

    def exact_date(self) -> date | None:
        """The day in `when`, or None for something vague like "mês passado"."""
        try:
            if brazilian_date := BRAZILIAN_DATE.search(self.when):
                day, month, year = map(int, brazilian_date.groups())
                return date(year, month, day)
            iso_date = ISO_DATE.search(self.when)
            return date.fromisoformat(iso_date[0]) if iso_date else None
        except ValueError:
            return None

    def summary(self) -> str:
        what_happened = self.what_happened.rstrip(".")
        return f"{what_happened}. Empresa: {self.company}. Quando: {self.when}."
