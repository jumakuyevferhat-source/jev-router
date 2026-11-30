# jev-router

A small decision/routing layer for messages that come into a business (WhatsApp, email, web forms).
It asks a cheap classifier model ([TypeSafe Jev](https://typesafe.ai)) four questions in **one call**,
then decides where the message should go. A large model (Claude, Codex) is only called when it is really needed.

Built for small businesses (clinics, hotels, shops) where most incoming messages are simple and
sending every one to a large model is slow and expensive.

## What it does

For every message, one Jev call returns:

| Question | Primitive | Output |
|---|---|---|
| Which intent? | `Choice` | one of your intents + probability of each |
| Is it urgent? | `Noul` | 0–1 probability |
| How much harm if we answer wrong? | `Score` | 0 = low, 1 = medium, 2 = high |
| Is the action hard to undo (refund, delete, cancel)? | `Noul` | 0–1 probability |

Then the thresholds in `config.yaml` decide, in this order:

```
low intent confidence             -> escalate to a large model   (escalate_to)
handler target is "drop"          -> do nothing
high risk or hard-to-undo action  -> human approval              (human_gate_to)
otherwise                         -> the handler in config.yaml
```

## Install

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt        # Windows: .venv\Scripts\pip
cp .env.example .env                             # put your TYPESAFE_API_KEY in .env
```

## Use

**Demo** (routes six sample messages and prints a table):
```bash
python demo.py
```

**From code:**
```python
from jev_router import JevRouter

with JevRouter() as router:
    d = router.route("I was charged twice, I want a refund now.")
    print(d.target)        # 'human'
    print(d.reason)        # why this decision was made
    print(d.signals.risk)  # e.g. 1.75
```

**HTTP service** (connect a WhatsApp bot, n8n, etc.):
```bash
uvicorn serve:app --port 8000
```

| Endpoint | What it does |
|---|---|
| `GET /health` | Is the service up |
| `POST /route` | `{"message": "..."}` → full decision object |
| `POST /skill` | `{"message": "...", "skills": {...}}` → which skill is needed |

**Skill picking:** instead of making a large model read a list of 100 tools, Jev picks the one
that is needed in a single call, and returns `None` when it is not sure:
```python
skill, confidence = router.pick_skill("let's deploy to production", {"deploy_prod": "...", "read_logs": "..."})
```

## Configuration

Edit `config.yaml`, no code changes needed: intents, where each intent goes, and thresholds.
Every intent must have a handler. If one is missing, loading fails with an error instead of silently dropping messages.

The sample `config.yaml` and `demo.py` use Turkish intent names and messages, because this was first
built for Turkish businesses. Rename them freely.

## Important limit

Jev does not make things up, but it can be **wrong**. If the right answer is not in your list, it still picks one from the list. So:
- Always include an `other` / `spam` intent.
- Do not lower `intent_confidence`. Send low-confidence cases to the large model.
- Always keep hard-to-undo actions behind the human gate.

## Cost

Input is $0.042 per million tokens, output is free. The demo (6 messages + 2 skill picks) uses about
3,400 tokens, roughly **$0.00014**.

## Türkçe

İşletmeye gelen mesajları (WhatsApp, mail, form) tek bir ucuz Jev çağrısıyla ayıklar: niyet, aciliyet, risk ve geri alınamazlık.
Basit mesajlar hazır akışa gider, riskli olanlar insana, emin olunamayanlar büyük modele (Claude) gider.
Ayarlar `config.yaml` dosyasında.

## License

MIT
