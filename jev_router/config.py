"""config.yaml dosyasini okur ve dogrular."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "config.yaml"


@dataclass(frozen=True)
class Handler:
    target: str
    note: str = ""


@dataclass(frozen=True)
class Config:
    model: str
    intents: dict[str, str]
    handlers: dict[str, Handler]
    thresholds: dict[str, float]
    escalate_to: str
    human_gate_to: str
    path: Path = field(default=DEFAULT_PATH, compare=False)

    @classmethod
    def load(cls, path: Path | str = DEFAULT_PATH) -> "Config":
        path = Path(path)
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))

        intents = dict(raw["intents"])
        handlers = {k: Handler(**v) for k, v in raw["handlers"].items()}

        # Her niyetin bir isleyicisi olmali, yoksa calisma aninda sessizce dusmesin
        eksik = set(intents) - set(handlers)
        if eksik:
            raise ValueError(f"config.yaml: su niyetlerin handler'i yok: {sorted(eksik)}")

        return cls(
            model=raw.get("model", "jev-latest"),
            intents=intents,
            handlers=handlers,
            thresholds={k: float(v) for k, v in raw["thresholds"].items()},
            escalate_to=raw["escalate_to"],
            human_gate_to=raw["human_gate_to"],
            path=path,
        )
