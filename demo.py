"""Ornek mesajlari karar katmanindan gecirir ve tabloyu basar."""
from dotenv import load_dotenv
load_dotenv()

from jev_router import JevRouter

MESAJLAR = [
    "Merhaba, 3+1 daireniz icin fiyat bilgisi alabilir miyim?",
    "Gecen hafta verdigim siparis hala gelmedi, kargo takip numarasi nedir?",
    "Kartimdan iki kez para cekilmis, derhal iadesini istiyorum.",
    "Yarin saat 14:00'e randevumu alabilir miyiz?",
    "MERHABA KAZANDINIZ TIKLAYIN https://bit.ly/xyz",
    "sey, su konuda bi bakabilir misiniz acaba",
]

SKILLS = {
    "github_pr_ac":      "GitHub'da yeni bir pull request acar",
    "github_issue_kapat": "Acik bir issue'yu kapatir",
    "deploy_prod":       "Uygulamayi production'a deploy eder",
    "log_oku":           "Servis loglarini okur ve hata arar",
    "db_yedek":          "Veritabani yedegi alir",
}


def main() -> None:
    with JevRouter() as router:
        toplam = 0
        print(f"{'MESAJ':<42} {'HEDEF':<16} {'NIYET':<9} {'GUVEN':>6} {'RISK':>5}  NOT")
        print("-" * 118)
        for m in MESAJLAR:
            d = router.route(m)
            toplam += d.usage["input_tokens"]
            bayrak = ("ACIL " if d.urgent else "") + ("ONAY" if d.needs_human else "")
            print(
                f"{m[:40]:<42} {d.target:<16} {d.signals.intent:<9} "
                f"{d.signals.intent_confidence:>5.0%} {d.signals.risk:>5.2f}  {bayrak} {d.reason}"
            )

        print("\n--- skill secimi (100 skill yerine tek Jev cagrisi) ---")
        for gorev in ["production'a cikalim", "dun gece servis coktu neden bakar misin"]:
            skill, guven = router.pick_skill(gorev, SKILLS)
            print(f"  {gorev:<45} -> {skill or 'BELIRSIZ (buyuk modele sor)'} ({guven:.0%})")

        print(f"\nToplam input token: {toplam}  (~${toplam * 0.042 / 1_000_000:.6f})")


if __name__ == "__main__":
    main()
