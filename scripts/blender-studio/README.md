# Локальная 3D-студия

Blender 5.3.0 установлен через Steam. Модели создаются через Python API Blender и сохраняются как редактируемые сцены с отдельными деталями, материалами, освещением и камерами.

| Модель | Настройки |
| --- | --- |
| `monokosour` | `steps`, `width`, `rise`, `run`, `tread_thickness`, `oak_color` |
| `cantilever` | `tread_count`, `width`, `rise`, `run`, `tread_thickness`, `wood_tone`, `led`, `led_strength`, `handrail` |
| `river-table` | `length`, `width`, `height`, `thickness`, `seed`, `wood_color`, `resin_color` |
| `spiral` | `steps`, `rise`, `outer_radius`, `sweep` в градусах, `wood_color` |
| `stringers` | `steps`, `width`, `rise`, `run`, `wood_tone`, `beam_wood`, `guard_sides`, `handrail` |
| `concrete-cladding` | `steps`, `width`, `rise`, `run`, `concrete_depth`, `cladding_ratio`, `covered_steps`, `wood_tone` |
| `wood-finishes` | `finishes`, `seed`, `texture_resolution` |

Размеры указываются в метрах. Передайте задание Codex обычным текстом. Например, попросите сделать консольную лестницу на 12 ступеней шириной 1,05 м с ореховой отделкой и тёплой подсветкой. Codex может передать эти параметры Blender через JSON-файл.

```json
{
  "cantilever": {"tread_count": 12, "width": 1.05, "wood_tone": "walnut", "led": true},
  "river-table": {"length": 2.1, "width": 0.96, "height": 0.75}
}
```

## Запуск Blender

Запускайте команды из корня сайта. Для анимации нужен FFmpeg с кодировщиком H.264. Укажите его расположение, если он отсутствует в PATH.

```powershell
$StudioBlender = 'C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe'
$StudioPrivate = 'C:/Users/User/.codex/visualizations/2026/11/18/01a1ee5a-04df-7250-92b4-48682dc89a11/blender-studio-private'
$StudioFFmpeg = 'C:/Users/User/.codex/visualizations/2026/11/18/01a1ee5a-04df-7250-92b4-48682dc89a11/articles-check/tgstories/ffmpeg-win-x86_64-v7.1.exe'
& $StudioBlender --background --factory-startup --threads 2 --python-exit-code 1 `
  --python scripts/blender-studio/studio.py -- --private-dir $StudioPrivate `
  --device cuda --ffmpeg $StudioFFmpeg
```

Пример одной модели с пользовательскими параметрами и пробным рендером. Профиль `preview` сохраняет результат в локальной папке студии.

```powershell
& $StudioBlender --background --factory-startup --threads 2 --python-exit-code 1 `
  --python scripts/blender-studio/studio.py -- --private-dir $StudioPrivate `
  --asset cantilever --config 'C:/path/to/variants.json' --quality preview --tasks scene stills
```

При отсутствии совместимого GPU используйте `--device cpu`. Доступные операции перечислены в `--tasks`. Для новой модели добавьте Python-модуль с функцией `build(config)` и зарегистрируйте его в `ASSETS` файла `studio.py`. Модуль возвращает объекты изделия и положение камеры. Скрипт студии добавляет окружение, сохраняет сцену и выпускает выбранные файлы.

Чтобы повторно собрать только лестницы второго этапа и материалы, укажите `--asset spiral stringers concrete-cladding wood-finishes`. Операция `--tasks scene textures` для `wood-finishes` создаёт сцену образцов и отдельные карты цвета, шероховатости и нормалей. Для отдельных вариантов выбирайте `natural-oak`, `american-walnut` или `smoked-oak` в параметре `finishes`.

## Результаты

- `scenes/*.blend` в папке студии содержат редактируемые модели. Исходники сохраняются за пределами каталога сайта. Сцена монокосоура содержит ключевые кадры сборки.
- `assets/images/blender/` содержит WebP-рендеры, крупные планы и PNG стола с прозрачным фоном.
- `renders/wood-finishes/textures/` в папке студии содержит девять бесшовных WebP-карт. Три цветовые карты также доступны на сайте в статье о древесине. При выборе отделки просмотр стола загружает соответствующую текстуру по запросу.
- `assets/media/blender/monokosour-assembly.mp4` содержит анимацию, отрендеренную в Blender из сохранённых ключевых кадров.
- `assets/models/blender/river-table.glb` содержит модель стола со встроенными текстурами. Страница столов запрашивает её только после нажатия кнопки 3D-просмотра.

На сайте рендеры подписаны как 3D-визуализации. Модели предназначены для показа конструкции и отделки. Для изготовления нужны замер и рабочий проект.
