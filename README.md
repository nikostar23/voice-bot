# Голос инструкции

Учебный Telegram-бот: принимает готовую инструкцию на русском языке и возвращает MP3. Текст не редактирует и содержание не проверяет.

Озвучка по умолчанию идёт через русские голоса Edge, ключ для этого не нужен. ElevenLabs можно включить в `.env`, если он есть.

## Что лежит в проекте

- `bot/` — код бота
- `docs/system_prompt.md` — системный промпт для GPTs
- `docs/knowledge_base.md` — FAQ, голоса, лимиты, символы
- `docs/documentation.md` — собранный документ с оглавлением
- `docs/Голос_инструкции.docx` — тот же документ для загрузки в Google Docs
- `docs/test_scenarios.md` — проверочные сценарии
- `examples/` — три вымышленных текста
- `demo/` — три MP3 по этим текстам
- `Dockerfile` и `docker-compose.yml` — запуск на сервере

## Как пользоваться ботом

1. Откройте бота в личном чате и отправьте `/start`.
2. Пришлите текст сообщением. Фото и PDF бот не читает.
3. При необходимости смените голос (Светлана или Дмитрий), скорость и сценарий: инструкция, обучение, памятка.
4. Нажмите «Озвучить» и дождитесь MP3.

Длиннее 4000 символов за один раз бот не берёт и сам текст не режет. Команды: `/help`, `/faq`, `/voices`, `/settings`, `/cancel`.

## Запуск на сервере

Нужны Docker и Docker Compose, исходящий доступ к `api.telegram.org` и к сервису озвучки (для режима `edge` это узлы Microsoft, для ElevenLabs — `api.elevenlabs.io`).

На машине, где будет крутиться бот:

1. Скопируйте проект на сервер.
2. Создайте бота у [@BotFather](https://t.me/BotFather) и возьмите токен.
3. В корне проекта выполните копирование примера окружения и вставьте токен:

```bash
cp .env.example .env
```

В `.env` строка должна быть такой: `TELEGRAM_BOT_TOKEN=123456:abc`. Файл `.env` на сервере не коммитьте.

4. Соберите и запустите:

```bash
docker compose up -d --build
```

5. Проверьте, что контейнер не перезапускается из-за пустого токена:

```bash
docker compose logs -f bot
```

В логе должна быть строка `Старт бота. Озвучка: edge`. После этого напишите боту `/start`.

Остановить:

```bash
docker compose down
```

Обновить код на сервере: заново скопировать файлы и снова выполнить `docker compose up -d --build`.

## ElevenLabs

В `.env` замените провайдер и заполните ключ и идентификаторы голосов из кабинета ElevenLabs:

```
TTS_PROVIDER=elevenlabs
ELEVENLABS_API_KEY=ключ
ELEVENLABS_MODEL=eleven_multilingual_v2
ELEVENLABS_VOICE_SVETLANA=id_голоса
ELEVENLABS_VOICE_DMITRY=id_голоса
```

Затем перезапустите контейнер той же командой `docker compose up -d --build`. Имена в боте останутся «Светлана» и «Дмитрий»: это подписи к выбранным голосам.

## Локальный запуск без Docker

```bash
python -m pip install -r requirements.txt
copy .env.example .env
python -m bot
```

На Linux и macOS вместо `copy` используйте `cp .env.example .env`.

Проверка логики текста без Telegram:

```bash
python -m unittest discover -s tests -v
```

Повторно собрать демонстрационные MP3, если папки `demo/` нет:

```bash
python scripts/make_demo_audio.py
```

Повторно собрать docx после правки документов:

```bash
python scripts/md_to_docx.py
```

Файл `docs/Голос_инструкции.docx` загружается в Google Drive и открывается через «Открыть с помощью Google Документов». Слева будет структура по заголовкам.

## Google Docs и GPTs

- Документ для навигации: `docs/Голос_инструкции.docx`.
- В поле Instructions вставляется `docs/system_prompt.md`.
- В знания ассистента кладётся `docs/knowledge_base.md`.

Бот и карточка GPTs решают разные части задания. Промпт описывает поведение. Бот это поведение выполняет и отдаёт файл.
