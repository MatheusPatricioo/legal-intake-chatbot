"""What the consumer has told so far. The code, not the model, knows when it is complete."""

from dataclasses import dataclass, fields
from typing import Self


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

    def summary(self) -> str:
        what_happened = self.what_happened.rstrip(".")
        return f"{what_happened}. Empresa: {self.company}. Quando: {self.when}."
