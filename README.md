# Photomaker

Скелет проекта для генерации и обработки фотографий по примерам `до/после`.

## Структура

```text
photomaker/
  assets/
    datasets/          # пары фото, по которым софт понимает стиль обработки
      example_style/
        before/
        after/
    stickers/          # PNG/WebP с прозрачностью для наложения
    pics/              # картинки для split-screen 70/30
    particles/         # частицы, шумы, блики, текстуры поверх фото
  config/
    default.yaml       # базовые настройки пайплайна
  data/
    input/             # исходные фото пользователя
    output/            # готовые изображения
  src/
    photomaker/        # основная часть программы
  tests/
```

## Быстрый старт

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
photomaker --input data/input/photo.jpg --output data/output/result.jpg
```

Windows install:

```powershell
.\install_requirements.bat
```

## Интерфейс

```powershell
streamlit run app.py
```

В интерфейсе можно загрузить фото, включить split-screen 52/48, добавить стикеры из `assets/stickers`, сгладить переход между исходником и правым `pic`, включить случайные эффекты blur/pixelate и скачать результат.

Windows-запуск с авто-поиском свободного порта:

```powershell
.\run_localhost.bat
```

Оптимизация тяжёлых ассетов перед push:

```powershell
.\optimize_assets.bat
```

Оригиналы складываются в `.asset_backups`, эта папка игнорируется git.

## Как добавлять датасет

1. Создай папку внутри `assets/datasets`, например `assets/datasets/cyber_blur`.
2. Внутри создай `before` и `after`.
3. Положи пары фото с одинаковыми именами:

```text
assets/datasets/cyber_blur/
  before/
    001.jpg
    002.jpg
  after/
    001.jpg
    002.jpg
```

Так программе будет проще сопоставлять исходник и желаемый результат.

## Текущий статус

Это стартовый каркас. CLI уже умеет:

- открыть исходное изображение;
- применить базовую цветокоррекцию из конфига;
- добавить split-screen 52/48 из папки `assets/pics`;
- сжимать исходник и правый `pic` в свои части split-screen;
- сглаживать границу через `Пикселизация`, `Размытие` или `Pixelsort` в статическом или динамическом режиме;
- обрабатывать края кадра через `Пикселизация`, `Размытие` или `Pixelsort` в статическом или динамическом режиме;
- включать потерю цвета исходника: хуже качество, меньше цвета, больше цифровой деградации;
- наложить крупные повернутые стикеры из `assets/stickers` только по углам исходника;
- включать или выключать квадратный аутлайн стикера, который поворачивается вместе со стикером;
- при выключенном split-screen добавлять 2 стикера поменьше ближе к углам;
- добавить случайные blur/pixelate-эффекты;
- наложить случайные texture particles из `assets/particles` через blend modes как в Photoshop;
- сохранить результат.

Дальше сюда можно подключить модель/нейросетевой обработчик, который будет обучаться или подбирать стиль по парам `before/after`.
