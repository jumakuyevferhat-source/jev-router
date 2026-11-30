"""
Jev karar katmani.

Gelen her mesaj icin TEK bir Jev cagrisi yapilir; niyet, aciliyet, risk ve
geri-alinamazlik ayni istekte sorulur. Sonuc esik degerlerine vurulur ve
mesajin nereye gidecegi belirlenir. Buyuk model (Claude/Codex) sadece
gercekten gerekiyorsa devreye girer.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path

from typesafe_sdk import TypeSafeClient, Noul, Choice, Score

from .config import Config


@dataclass
class Signals:
    """Jev'in dondurduğu ham olculer."""
    intent: str
    intent_confidence: float
    intent_probabilities: dict[str, float]
    urgency: float          # 0-1 olasilik
    risk: float             # 0=dusuk, 1=orta, 2=yuksek
    risk_confidence: float
    irreversible: float     # 0-1 olasilik


@dataclass
class Decision:
    target: str             # llm:claude / skill:x / tool:x / human / drop
    reason: str             # bu karar neden verildi
    urgent: bool
    needs_human: bool
    signals: Signals
    usage: dict[str, int]

    def to_dict(self) -> dict:
        d = asdict(self)
        d["signals"] = asdict(self.signals)
        return d


class JevRouter:
    """Uzun omurlu bir nesne: bir kere kur, her mesaj icin route() cagir."""

    def __init__(self, config: Config | None = None, config_path: Path | str | None = None):
        if config is not None:
            self.config = config
        elif config_path is not None:
            self.config = Config.load(config_path)
        else:
            self.config = Config.load()
        self._client = TypeSafeClient()

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "JevRouter":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    # ---------------------------------------------------------------- sorular
    def _questions(self) -> dict:
        return {
            "niyet": Choice(
                instructions="Bu mesaj hangi kategoriye giriyor?",
                criteria=self.config.intents,
            ),
            "aciliyet": Noul(
                instructions="Bu mesaj acil, hemen cevap bekleyen bir durum mu ifade ediyor?"
            ),
            "risk": Score(
                instructions="Bu mesaja yanlis cevap verilirse olusacak zarar ne seviyede?",
                criteria=["dusuk", "orta", "yuksek"],
            ),
            "geri_alinamaz": Noul(
                instructions=(
                    "Bu istek yerine getirilirse para transferi, iade, silme, iptal gibi "
                    "geri alinmasi zor bir islem yapilmis olur mu?"
                )
            ),
        }

    # ----------------------------------------------------------------- karar
    def route(self, message: str) -> Decision:
        r = self._client.system_one(
            message, self._questions(), model=self.config.model
        )

        niyet = r.answers["niyet"]
        risk = r.answers["risk"]

        s = Signals(
            intent=niyet.choice,
            intent_confidence=niyet.confidence,
            intent_probabilities=dict(niyet.probabilities),
            urgency=r.answers["aciliyet"].noul,
            risk=risk.score,
            risk_confidence=risk.confidence,
            irreversible=r.answers["geri_alinamaz"].noul,
        )

        t = self.config.thresholds
        urgent = s.urgency >= t["urgency"]
        needs_human = s.risk >= t["risk"] or s.irreversible >= t["irreversible"]

        handler = self.config.handlers[s.intent]

        # Sira onemli: once guven, sonra "hicbir sey yapma", sonra risk kapisi.
        if s.intent_confidence < t["intent_confidence"]:
            target = self.config.escalate_to
            reason = (
                f"niyet guveni dusuk ({s.intent_confidence:.0%} < "
                f"{t['intent_confidence']:.0%}) -> buyuk modele devredildi"
            )
        elif handler.target == "drop":
            # Zaten islem yapilmayacaksa risk kapisini calistirmanin anlami yok.
            needs_human = False
            target = "drop"
            reason = f"'{s.intent}' ({s.intent_confidence:.0%} guven) - islem yapilmadi"
        elif needs_human:
            target = self.config.human_gate_to
            reason = (
                f"'{s.intent}' ama risk={s.risk:.2f} / geri-alinamaz="
                f"{s.irreversible:.0%} -> insan onayi gerekli"
            )
        else:
            target = handler.target
            reason = f"'{s.intent}' ({s.intent_confidence:.0%} guven)" + (
                f" - {handler.note}" if handler.note else ""
            )

        return Decision(
            target=target,
            reason=reason,
            urgent=urgent,
            needs_human=needs_human,
            signals=s,
            usage={"input_tokens": r.usage.input_tokens, "output_tokens": r.usage.output_tokens},
        )

    # ------------------------------------------------------- skill secimi
    def pick_skill(self, message: str, skills: dict[str, str], min_confidence: float = 0.6):
        """
        Elinde 100 skill varsa hepsini buyuk modele okutmak yerine
        hangisinin gerektigini Jev'e sec.

        skills: {"skill_adi": "ne ise yaradigi"}
        Donen: (skill_adi | None, guven)  — guven dusukse None doner.
        """
        r = self._client.system_one(
            message,
            {"skill": Choice(
                instructions="Bu gorevi yapmak icin asagidakilerden hangisi gerekli?",
                criteria=skills,
            )},
            model=self.config.model,
        )
        a = r.answers["skill"]
        return (a.choice if a.confidence >= min_confidence else None), a.confidence
