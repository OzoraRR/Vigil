"""Explicit source columns for the three-field Sprint 1 exercise."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Mapping:
    duration: str
    unit: str
    forward: str
    backward: str

    def preview(self, header: list[str]) -> dict[str, int]:
        columns = [name.strip() for name in header]
        if self.unit not in ("us", "s"):
            raise ValueError(f"Unknown duration unit: {self.unit}")
        required = (self.duration, self.forward, self.backward)
        if len(set(required)) != 3:
            raise ValueError("Each feature requires a distinct source")
        for name in required:
            if columns.count(name) != 1:
                raise ValueError(
                    f"Expected one column named {name}, found {columns.count(name)}"
                )
        return dict(
            zip(
                ("duration_s", "fwd_packets", "bwd_packets"),
                (columns.index(name) for name in required),
                strict=True,
            )
        )


CIC = Mapping("Flow Duration", "us", "Total Fwd Packets", "Total Backward Packets")
