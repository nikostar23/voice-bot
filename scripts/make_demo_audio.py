"""Собрать демонстрационные MP3 из текстов в examples/."""

import asyncio
import sys
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
OUT = ROOT / "demo"

JOBS = [
    ("01_korotkaya_instrukciya.txt", "01_instrukciya_svetlana.mp3", "ru-RU-SvetlanaNeural", "+0%"),
    ("02_obuchenie.txt", "02_obuchenie_dmitry.mp3", "ru-RU-DmitryNeural", "-15%"),
    ("03_pamyatka.txt", "03_pamyatka_svetlana.mp3", "ru-RU-SvetlanaNeural", "+0%"),
]


async def save_with_retries(text: str, voice: str, rate: str, target: Path) -> None:
    last_error: Exception | None = None
    for attempt in range(1, 4):
        try:
            await edge_tts.Communicate(text, voice, rate=rate).save(str(target))
            print(f"{target.name}: {target.stat().st_size} байт")
            return
        except Exception as exc:
            last_error = exc
            print(f"{target.name}: попытка {attempt} не удалась, повтор через несколько секунд")
            await asyncio.sleep(3)
    assert last_error is not None
    raise last_error


async def main() -> None:
    OUT.mkdir(exist_ok=True)
    for source_name, target_name, voice, rate in JOBS:
        text = (EXAMPLES / source_name).read_text(encoding="utf-8").strip()
        await save_with_retries(text, voice, rate, OUT / target_name)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:
        print(f"Не удалось собрать демо-аудио: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
