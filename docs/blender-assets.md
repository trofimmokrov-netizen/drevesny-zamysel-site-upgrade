# Ресурсы Blender для сайта

Скрипт `scripts/blender-studio/pipeline.py` показывает каталог, проверяет файлы сайта и запускает выбранные генераторы. Для запуска подходит Python из комплекта Blender. Запускайте команды из корня проекта.

```powershell
$blenderApp = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$blenderPython = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/5.3/python/bin/python.exe'
$studioLibrary = 'C:/path/to/blender-studio-private'

& $blenderPython scripts/blender-studio/pipeline.py list
& $blenderPython scripts/blender-studio/pipeline.py check
& $blenderPython scripts/blender-studio/pipeline.py render service-lighting --blender $blenderApp --private-dir $studioLibrary
```

В `list` и `check` можно указать несколько ресурсов или групп. `render` требует явного выбора. Если все файлы выбранного ресурса проходят проверку, повторный запуск их пропускает. `--force` пересоздаёт ресурс, а `--dry-run` показывает запланированный запуск Blender без записи.

| Группа | Файлы сайта | Проверки |
| --- | --- | --- |
| `icons` | Полосы кадров WebP для иконок | 1664 × 96 px и до 36 КБ на полосу |
| `services` | Рендеры для карточек услуг | WebP 288 × 216 px и до 35 КиБ на изображение |
| `backdrops` | Декоративный фон галереи | WebP 640 × 360 px и до 22 КиБ |
| `films` | Обложки и ролики | WebP 864 × 576 px до 85 КБ, немой H.264 в MP4 576 × 384 px до 500 КБ, индекс перед видеоданными |
| `finishes` | Карты цвета, нормалей и шероховатости | WebP 768 × 768 px для цвета и 384 × 384 px для дополнительных карт |
| `samples` | Сравнение трёх пород в конструкторе лестниц | WebP 480 × 320 px и до 40 КиБ на изображение |
| `models` | Ступень и опоры стола в GLB и JSON | GLB 2.0 со встроенными ресурсами и лимит размера каждого файла |

Для `monokosour-assembly`, `cantilever-lighting` и `table-workshop` нужны соответственно `scenes/monokosour.blend`, `scenes/cantilever-preview.blend` и `scenes/river-table-preview.blend` в локальной библиотеке. `list` отмечает рендеры отделок, которые доступны только для проверки по уже готовым картам.

После рендера экспорт переносит индекс MP4 к началу файла и проверяет смещения кадров. Ролики, экспортированные ранее из Blender, можно подготовить без повторного рендера и перекодирования.

```powershell
& $blenderPython scripts/blender-studio/web_mp4.py assets/media/blender/table-workshop.mp4
```

## Варианты материала и света

`--seed` задаёт рисунок волокон для `warm-oak` и `american-white-oak`. Пропорции образца и набор карт сохраняются. `--backdrop` меняет цвет фона карточек услуг. Три значения задаются в линейном RGB от 0 до 1. Передача любого из этих параметров явно запускает новый экспорт.

```powershell
$studioPreview = 'C:/path/to/local-preview'
& $blenderPython scripts/blender-studio/pipeline.py render warm-oak --seed 7731 --blender $blenderApp --private-dir $studioLibrary --output-root $studioPreview
& $blenderPython scripts/blender-studio/pipeline.py render service-renovation --backdrop 0.05 0.07 0.06 --blender $blenderApp --private-dir $studioLibrary --output-root $studioPreview
& $blenderPython scripts/blender-studio/pipeline.py check warm-oak service-renovation --output-root $studioPreview
```

Экспорт проходит во временной папке, а файлы сайта заменяются после проверки полного набора. Blender-сцена сохраняется отдельно в `generated/<ресурс>/<хеш>/` внутри локальной библиотеки. Редактируемые оригиналы в `scenes/` сохраняются. Используйте `--output-root` для пробы, когда нужно сравнить разные варианты до обновления сайта.

После изменения ресурсов откройте использующие их страницы. Проверьте анимации в Chrome с мышью, клавиатурой и на узкой ширине, загрузку видео по запросу и статичный вид при уменьшенном движении. `check` проверяет контейнеры, размеры и вес файлов. Внешний вид и фактическое воспроизведение проверяются в браузере.

- [Материалы и геометрия лестниц](stair-materials.md)
- [Модели и материалы столов](table-blender.md)
