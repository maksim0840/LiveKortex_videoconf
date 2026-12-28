import ctypes as C
import hashlib
import json
import math
import shutil
import struct
from html import escape
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parents[1]
PUBLIC = ROOT / 'public'
SOURCE = PROJECT / 'output/imagegen/live-kortex-linked-styles/02-rounded.png'
BG = '#070707'
WHITE = '#f0f0f0'
CORAL = '#ff6352'

cairo = C.CDLL('libcairo.so.2')
rsvg = C.CDLL('librsvg-2.so.2')
gobject = C.CDLL('libgobject-2.0.so.0')


def signature(lib, name, args, result=None):
    function = getattr(lib, name)
    function.argtypes = args
    function.restype = result
    return function


surface_create = signature(cairo, 'cairo_image_surface_create', [C.c_int, C.c_int, C.c_int], C.c_void_p)
context_create = signature(cairo, 'cairo_create', [C.c_void_p], C.c_void_p)
context_destroy = signature(cairo, 'cairo_destroy', [C.c_void_p])
surface_destroy = signature(cairo, 'cairo_surface_destroy', [C.c_void_p])
write_png = signature(cairo, 'cairo_surface_write_to_png', [C.c_void_p, C.c_char_p], C.c_int)
handle_create = signature(rsvg, 'rsvg_handle_new_from_file', [C.c_char_p, C.c_void_p], C.c_void_p)
render_cairo = signature(rsvg, 'rsvg_handle_render_cairo', [C.c_void_p, C.c_void_p], C.c_int)
unref = signature(gobject, 'g_object_unref', [C.c_void_p])
select_font = signature(cairo, 'cairo_select_font_face', [C.c_void_p, C.c_char_p, C.c_int, C.c_int])
set_font_size = signature(cairo, 'cairo_set_font_size', [C.c_void_p, C.c_double])
text_path = signature(cairo, 'cairo_text_path', [C.c_void_p, C.c_char_p])
new_path = signature(cairo, 'cairo_new_path', [C.c_void_p])


class Header(C.Structure):
    _fields_ = [('type', C.c_int), ('length', C.c_int)]


class Point(C.Structure):
    _fields_ = [('x', C.c_double), ('y', C.c_double)]


class PathData(C.Union):
    _fields_ = [('header', Header), ('point', Point)]


class CairoPath(C.Structure):
    _fields_ = [('status', C.c_int), ('data', C.POINTER(PathData)), ('num_data', C.c_int)]


class Extents(C.Structure):
    _fields_ = [(name, C.c_double) for name in ['x_bearing', 'y_bearing', 'width', 'height', 'x_advance', 'y_advance']]


copy_path = signature(cairo, 'cairo_copy_path', [C.c_void_p], C.POINTER(CairoPath))
path_destroy = signature(cairo, 'cairo_path_destroy', [C.POINTER(CairoPath)])
text_extents = signature(cairo, 'cairo_text_extents', [C.c_void_p, C.c_char_p, C.POINTER(Extents)])


def number(value):
    return f'{value:.3f}'.rstrip('0').rstrip('.')


def lettering(text, size, bold=False):
    surface = surface_create(0, 1, 1)
    context = context_create(surface)
    select_font(context, b'DejaVu Sans', 0, int(bold))
    set_font_size(context, size)
    commands = []
    cursor = 0
    for character in text:
        new_path(context)
        extents = Extents()
        text_extents(context, character.encode(), C.byref(extents))
        text_path(context, character.encode())
        path = copy_path(context)
        index = 0
        while index < path.contents.num_data:
            item = path.contents.data[index].header
            points = [path.contents.data[index + offset].point for offset in range(1, item.length)]
            if item.type == 0:
                commands.append(f'M{number(points[0].x + cursor)} {number(points[0].y)}')
            elif item.type == 1:
                commands.append(f'L{number(points[0].x + cursor)} {number(points[0].y)}')
            elif item.type == 2:
                commands.append('C' + ' '.join(f'{number(p.x + cursor)} {number(p.y)}' for p in points))
            elif item.type == 3:
                commands.append('Z')
            index += item.length
        path_destroy(path)
        cursor += extents.x_advance
    context_destroy(context)
    surface_destroy(surface)
    return ' '.join(commands), cursor


def text(text, x, baseline, size, color=WHITE, bold=False):
    data, width = lettering(text, size, bold)
    return f'<path fill="{color}" transform="translate({number(x)} {number(baseline)})" d="{data}"/>', width


def rounded_path(points, radius=10):
    corners = []
    for index, point in enumerate(points):
        previous = points[index - 1]
        following = points[(index + 1) % len(points)]
        before = math.dist(point, previous)
        after = math.dist(point, following)
        inset = min(radius, before / 2, after / 2)
        start = tuple(point[axis] + (previous[axis] - point[axis]) * inset / before for axis in (0, 1))
        end = tuple(point[axis] + (following[axis] - point[axis]) * inset / after for axis in (0, 1))
        corners.append((start, point, end))
    result = [f'M{number(corners[0][0][0])} {number(corners[0][0][1])}']
    for start, point, end in corners:
        result.append(f'L{number(start[0])} {number(start[1])} Q{number(point[0])} {number(point[1])} {number(end[0])} {number(end[1])}')
    return ' '.join(result) + ' Z'


POINTS = [(128, 180), (184, 180), (184, 128), (328, 128), (328, 180), (280, 180), (280, 224), (208, 224), (208, 288), (184, 288), (184, 332), (128, 332)]
PATH = rounded_path(POINTS)


def mark(scale=1, monochrome=False):
    first, second = ('#000', '#000') if monochrome else (WHITE, CORAL)
    return f'<g transform="translate(256 256) scale({number(scale)}) translate(-256 -256)"><path fill="{first}" d="{PATH}"/><path fill="{second}" transform="rotate(180 256 256)" d="{PATH}"/></g>'


def place_mark(x, y, size, scale=1, monochrome=False):
    return f'<g transform="translate({number(x)} {number(y)}) scale({number(size / 512)})">{mark(scale, monochrome)}</g>'


def svg(width, height, body, title, background=None):
    backdrop = f'<rect width="{width}" height="{height}" fill="{background}"/>' if background else ''
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img"><title>{escape(title)}</title>{backdrop}{body}</svg>\n'


def save_svg(path, width, height, body, title, background=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg(width, height, body, title, background))
    return path


def render(path, width, height, target):
    handle = handle_create(str(path).encode(), None)
    if not handle:
        raise RuntimeError(f'Cannot load {path}')
    surface = surface_create(0, width, height)
    context = context_create(surface)
    if not render_cairo(handle, context):
        raise RuntimeError(f'Cannot render {path}')
    status = write_png(surface, str(target).encode())
    context_destroy(context)
    surface_destroy(surface)
    unref(handle)
    if status:
        raise RuntimeError(f'Cannot write {target}: {status}')


def render_icon(name, size, scale):
    source = save_svg(ROOT / 'sources' / f'{name}.svg', size, size, place_mark(0, 0, size, scale), 'Live Kortex', BG)
    output = PUBLIC / ('images' if name == 'live-kortex-apple-touch' else 'icons') / f'{name}.png'
    output.parent.mkdir(parents=True, exist_ok=True)
    render(source, size, size, output)
    return output


for folder in [PUBLIC / 'icons', PUBLIC / 'images', ROOT / 'sources', ROOT / 'previews']:
    folder.mkdir(parents=True, exist_ok=True)
shutil.copy2(SOURCE, ROOT / 'selected-reference.png')
shutil.copy2(PROJECT / 'frontend/public/favicon.ico', ROOT / 'previews/livekit-original.ico')

save_svg(PUBLIC / 'images/live-kortex-mark.svg', 512, 512, mark(), 'Live Kortex')
render_icon('icon-192', 192, 1.25)
render_icon('icon-512', 512, 1.25)
render_icon('icon-maskable-512', 512, 1)
render_icon('live-kortex-apple-touch', 180, 1.25)
save_svg(PUBLIC / 'images/live-kortex-safari-pinned-tab.svg', 512, 512, mark(1.5, True), 'Live Kortex')

frames = []
for size in [16, 32, 48]:
    source = save_svg(ROOT / 'sources' / f'favicon-{size}.svg', size, size, place_mark(0, 0, size, 1.5), 'Live Kortex', BG)
    output = ROOT / 'previews' / f'favicon-{size}.png'
    render(source, size, size, output)
    frames.append((size, output.read_bytes()))
offset = 6 + 16 * len(frames)
directory = bytearray(struct.pack('<HHH', 0, 1, len(frames)))
payload = bytearray()
for size, data in frames:
    directory.extend(struct.pack('<BBBBHHII', size, size, 0, 0, 1, 32, len(data), offset))
    payload.extend(data)
    offset += len(data)
(PUBLIC / 'favicon.ico').write_bytes(directory + payload)

live, live_width = text('Live', 168, 107, 96, WHITE, True)
kortex, kortex_width = text('Kortex', 168 + live_width + 26, 107, 96, CORAL, True)
WORDMARK_WIDTH = math.ceil(168 + live_width + 26 + kortex_width + 8)
WORDMARK_BODY = place_mark(-44, -44, 232) + live + kortex
wordmark = save_svg(PUBLIC / 'images/live-kortex-home.svg', WORDMARK_WIDTH, 144, WORDMARK_BODY, 'Live Kortex')
render(wordmark, WORDMARK_WIDTH, 144, PUBLIC / 'images/live-kortex-home.png')

OG_WIDTH = 2000
OG_HEIGHT = 1000
headline_live, width_live = lettering('Live', 148, True)
headline_kortex, width_kortex = lettering('Kortex', 148, True)
headline_width = width_live + 40 + width_kortex
headline_x = (OG_WIDTH - headline_width) / 2
OG_BODY = place_mark(640, -55, 720)
OG_BODY += f'<path fill="{WHITE}" transform="translate({number(headline_x)} 650)" d="{headline_live}"/>'
OG_BODY += f'<path fill="{CORAL}" transform="translate({number(headline_x + width_live + 40)} 650)" d="{headline_kortex}"/>'
subtitle_path, subtitle_width = lettering('Видеоконференции', 44)
OG_BODY += f'<path fill="#a0a0a0" transform="translate({number((OG_WIDTH - subtitle_width) / 2)} 744)" d="{subtitle_path}"/>'
OG_BODY += '<path d="M120 866H1880" stroke="#262626" stroke-width="2"/>'
attribution, _ = text('Built with LiveKit', 120, 929, 32, '#a0a0a0')
OG_BODY += attribution
og_source = save_svg(ROOT / 'sources/live-kortex-open-graph.svg', OG_WIDTH, OG_HEIGHT, OG_BODY, 'Live Kortex — видеоконференции. Built with LiveKit', BG)
render(og_source, OG_WIDTH, OG_HEIGHT, PUBLIC / 'images/live-kortex-open-graph.png')

board = text('Live Kortex · комплект для проверки', 80, 84, 40, WHITE, True)[0]
board += text('На основе выбранной иконки «Мягкие углы»', 80, 130, 23, '#999')[0]
board += '<rect x="80" y="180" width="340" height="340" rx="24" fill="#070707" stroke="#333"/>'
board += place_mark(90, 190, 320, 1.25)
board += text('Иконка приложения', 80, 565, 24)[0]
board += f'<g transform="translate(500 220) scale({number(min(1.15, 1000 / WORDMARK_WIDTH))})">{WORDMARK_BODY}</g>'
board += text('Иконки вкладки: 16 / 32 / 48 px', 500, 425, 24, '#aaa')[0]
for x, size in [(500, 16), (570, 32), (660, 48)]:
    board += f'<rect x="{x}" y="450" width="{size}" height="{size}" fill="{BG}"/>'
    board += place_mark(x, 450, size, 1.5)
board += '<rect x="1040" y="418" width="100" height="100" rx="12" fill="#eee"/>'
board += place_mark(1040, 418, 100, 1.5, True)
board += text('Safari', 1050, 555, 20, '#aaa')[0]
board += text('Превью ссылки · 2000 × 1000', 80, 640, 24)[0]
board += f'<g transform="translate(80 680) scale(.72)"><rect width="2000" height="1000" rx="12" fill="{BG}"/>{OG_BODY}</g>'
board_source = save_svg(ROOT / 'previews/review-sheet.svg', 1600, 1460, board, 'Комплект Live Kortex для проверки', '#151517')
render(board_source, 1600, 1460, ROOT / 'review-sheet.png')

replacements = [
    ('public/favicon.ico', 'public/favicon.ico', 'Вкладка браузера', 'ICO: 16, 32, 48 px'),
    ('public/icons/icon-192.png', 'public/icons/icon-192.png', 'Установка приложения', '192 × 192'),
    ('public/icons/icon-512.png', 'public/icons/icon-512.png', 'Большая иконка приложения', '512 × 512'),
    ('public/icons/icon-maskable-512.png', 'public/icons/icon-maskable-512.png', 'Маскируемая иконка', '512 × 512'),
    ('public/images/livekit-apple-touch.png', 'public/images/live-kortex-apple-touch.png', 'Домашний экран iOS', '180 × 180'),
    ('public/images/livekit-safari-pinned-tab.svg', 'public/images/live-kortex-safari-pinned-tab.svg', 'Монохромный знак Safari', 'SVG 512 × 512'),
    ('public/images/livekit-meet-home.svg', 'public/images/live-kortex-home.svg', 'Логотип входа и регистрации', f'SVG {WORDMARK_WIDTH} × 144'),
    ('public/images/livekit-meet-open-graph.png', 'public/images/live-kortex-open-graph.png', 'Превью ссылки', '2000 × 1000'),
]
inventory = []
for current, candidate, purpose, dimensions in replacements:
    original = PROJECT / 'frontend' / current
    inventory.append({'current': str(original.relative_to(PROJECT)), 'candidate': candidate, 'purpose': purpose, 'dimensions': dimensions, 'original_sha256': hashlib.sha256(original.read_bytes()).hexdigest()})
(ROOT / 'replacement-map.json').write_text(json.dumps({'status': 'review_only', 'source': str(SOURCE.relative_to(PROJECT)), 'palette': {'background': BG, 'white': WHITE, 'coral': CORAL}, 'assets': inventory, 'integration_notes': ['Файлы frontend не изменены.', 'При внедрении заменить метаданные LiveKit Meet и внешнюю ссылку Open Graph в app/layout.tsx.', 'Для логотипа обновить размеры, alt и aria-label в lib/AuthForm.tsx.', 'Для приложения обновить name и short_name в app/manifest.ts.', 'Apple Touch соответствует объявленному размеру 180 × 180.', 'Фото виртуальных фонов, нейтральные шаблоны и скриншоты интерфейса в этот комплект не входят.']}, ensure_ascii=False, indent=2))

cards = []
for asset in inventory:
    name = asset['candidate']
    visual = 'previews/favicon-48.png' if name.endswith('.ico') else name
    panel_class = 'light-panel' if 'safari' in name else ''
    cards.append(f'<article><h2>{escape(asset["purpose"])}</h2><a class="asset {panel_class}" href="{name}"><img src="{visual}" alt="{escape(asset["purpose"])}"></a><p>{escape(asset["dimensions"])}</p><a download href="{name}">{escape(Path(name).name)}</a></article>')
html = '''<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Live Kortex · комплект для проверки</title><style>
*{box-sizing:border-box}body{margin:0;padding:40px 24px;background:#151517;color:#f0f0f0;font:15px/1.5 system-ui,sans-serif}main{max-width:1450px;margin:auto}h1{font-size:30px;margin:0 0 8px}p{color:#aaa}a{color:#ff8a75}section{margin:32px 0}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px}article{padding:18px;border:1px solid #333;border-radius:12px;background:#1a1a1c}h2{font-size:19px;margin:0 0 14px}.asset{height:240px;background:#070707;display:flex;align-items:center;justify-content:center}.asset img{max-width:100%;max-height:100%;object-fit:contain}.light-panel{background:#eee}.compare{display:grid;grid-template-columns:1fr 1fr;gap:24px}.compare img{width:100%;max-width:420px;display:block;margin:auto}.tabs{display:flex;gap:28px;align-items:center;flex-wrap:wrap;padding:20px;background:#242426;border-radius:10px}.tab{display:flex;gap:10px;align-items:center}.tab img{flex:none}.masks{display:flex;gap:28px;flex-wrap:wrap}.masks figure{margin:0;text-align:center}.masks img{width:160px;height:160px}.circle{border-radius:50%}.rounded{border-radius:25%}.note{border-left:3px solid #ff6352;padding-left:16px}.actions{display:flex;gap:20px;flex-wrap:wrap}@media(max-width:1050px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:650px){.grid,.compare{grid-template-columns:1fr}}
</style></head><body><main><h1>Live Kortex · комплект для проверки</h1><p class="note">Восемь ресурсов подготовлены отдельно. Файлы действующего фронтенда не заменены. Выбранный знак перенесён в SVG с ровными заливками и одинаковой геометрией во всех экспортируемых размерах.</p><div class="actions"><a href="review-sheet.png">Общий лист PNG</a><a href="replacement-map.json">Карта замен</a><a href="public/images/live-kortex-mark.svg">Исходный векторный знак</a></div><section><h2>Выбранная картинка и векторная версия</h2><div class="compare"><article><h2>Выбранный вариант</h2><img src="selected-reference.png" alt="Выбранная иконка Мягкие углы"></article><article><h2>Подготовленный вектор</h2><img src="public/icons/icon-maskable-512.png" alt="Векторный знак с безопасными отступами"></article></div></section><section><h2>Иконки во вкладках</h2><div class="tabs">'''
for size in [16, 32, 48]:
    html += f'<div class="tab"><img src="previews/livekit-original.ico" width="{size}" height="{size}" alt="LiveKit Meet">LiveKit Meet</div><div class="tab"><img src="previews/favicon-{size}.png" width="{size}" height="{size}" alt="Live Kortex">Live Kortex · {size} px</div>'
html += '''</div></section><section><h2>Обрезка маскируемой иконки</h2><div class="masks"><figure><img class="circle" src="public/icons/icon-maskable-512.png" alt="Круглая маска"><figcaption>Круг</figcaption></figure><figure><img class="rounded" src="public/icons/icon-maskable-512.png" alt="Скруглённая маска"><figcaption>Скруглённый квадрат</figcaption></figure><figure><img src="public/icons/icon-maskable-512.png" alt="Квадратная маска"><figcaption>Квадрат</figcaption></figure></div></section><section><h2>Ресурсы для фронтенда</h2><div class="grid">'''+''.join(cards)+'''</div></section><p>Дополнительно: <a href="public/images/live-kortex-home.png">логотип PNG</a>. Фотографии фонов, шаблоны и скриншоты интерфейса не изменялись.</p></main></body></html>'''
(ROOT / 'preview.html').write_text(html)
print(json.dumps({'output': str(ROOT), 'replacement_assets': len(inventory), 'wordmark': [WORDMARK_WIDTH, 144]}, ensure_ascii=False))
