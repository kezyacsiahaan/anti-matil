"""Design system ANTI MATIL: komponen HTML kecil yang dipakai ulang di semua halaman.

Setiap fungsi di sini mengembalikan *string* HTML. Semua teks dari pengguna
WAJIB melewati fungsi `e()` (escape) agar aman dari XSS.

Contoh:
    badge('Selesai', 'success')  ->  '<span class="badge badge-success">Selesai</span>'
"""
import hashlib
import json
from datetime import date, datetime
from html import escape


# ---------------------------------------------------------------------------
# Utilitas teks
# ---------------------------------------------------------------------------

def e(value):
    """Escape teks agar aman ditaruh di dalam HTML (termasuk atribut)."""
    return escape(str(value), quote=True)


def display_name(label):
    """Label anggota di algoritma berbentuk 'Alice · #3'. Untuk tampilan cukup 'Alice'."""
    return str(label).split(' · #')[0]


def initials(name):
    words = display_name(name).split()
    if not words:
        return '?'
    if len(words) == 1:
        return words[0][:2].upper()
    return (words[0][0] + words[-1][0]).upper()


MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des']
DAY_SHORT = ['Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab', 'Min']


def to_date(value):
    """Ubah string ISO ('2026-12-06') menjadi objek date. Kembalikan None jika gagal."""
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def format_date(value, with_year=False):
    d = to_date(value)
    if d is None:
        return e(value)
    text = f'{d.day} {MONTHS[d.month - 1]}'
    return text + f' {d.year}' if with_year else text


def relative_deadline(value, today=None):
    """Teks singkat seperti 'Hari ini', 'Besok', '3 hari lagi', 'Terlambat 2 hari'."""
    d = to_date(value)
    if d is None:
        return ''
    diff = (d - (today or date.today())).days
    if diff == 0:
        return 'Hari ini'
    if diff == 1:
        return 'Besok'
    if diff > 1:
        return f'{diff} hari lagi'
    return f'Terlambat {-diff} hari'


def deadline_tone(value, done=False, today=None):
    """Warna badge deadline: merah jika lewat, kuning jika <= 3 hari."""
    d = to_date(value)
    if done or d is None:
        return 'neutral'
    diff = (d - (today or date.today())).days
    if diff < 0:
        return 'danger'
    if diff <= 3:
        return 'warning'
    return 'neutral'


def hours(value):
    """3.0 -> '3', 2.5 -> '2.5' (tanpa angka nol yang tidak perlu)."""
    try:
        return f'{float(value):g}'
    except (TypeError, ValueError):
        return e(value)


def format_timestamp(value):
    """'2026-12-06T14:05' -> 'Hari ini, 14:05' atau '4 Des, 14:05'."""
    try:
        moment = datetime.fromisoformat(str(value))
    except ValueError:
        return ''
    clock_text = moment.strftime('%H:%M')
    if moment.date() == date.today():
        return f'Hari ini, {clock_text}'
    return f'{format_date(moment.date())}, {clock_text}'


# ---------------------------------------------------------------------------
# Ikon SVG (gaya garis, 24x24). Satu sumber agar semua ikon konsisten.
# ---------------------------------------------------------------------------

ICONS = {
    'home': '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V21h14V9.5"/><path d="M10 21v-6h4v6"/>',
    'folder': '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    'check-square': '<rect x="3" y="3" width="18" height="18" rx="4"/><path d="m8 12 3 3 5-6"/>',
    'calendar': '<rect x="3" y="4.5" width="18" height="16.5" rx="3"/><path d="M16 2.5v4M8 2.5v4M3 10h18"/>',
    'settings': '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
    'users': '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><path d="M16 4.5a3.5 3.5 0 0 1 0 7"/><path d="M21.5 20a6.5 6.5 0 0 0-3.5-5.8"/>',
    'user': '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
    'chart': '<path d="M3 3v18h18"/><path d="M8 17v-5M13 17V8M18 17v-9"/>',
    'scale': '<path d="M12 3v18M7 21h10M4 7h16"/><path d="m7 7-3 7a3 3 0 0 0 6 0z"/><path d="m17 7-3 7a3 3 0 0 0 6 0z"/>',
    'clock': '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    'message': '<path d="M21 12a8 8 0 0 1-11.6 7.1L4 21l1.9-5.4A8 8 0 1 1 21 12z"/>',
    'star': '<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1 6.2L12 17.3l-5.5 2.9 1-6.2L3 9.6l6.2-.9z"/>',
    'plus': '<path d="M12 5v14M5 12h14"/>',
    'logout': '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="m16 17 5-5-5-5"/><path d="M21 12H9"/>',
    'login': '<path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4"/><path d="m10 17 5-5-5-5"/><path d="M15 12H3"/>',
    'chevron-left': '<path d="m15 18-6-6 6-6"/>',
    'chevron-right': '<path d="m9 18 6-6-6-6"/>',
    'chevron-down': '<path d="m6 9 6 6 6-6"/>',
    'menu': '<path d="M4 6h16M4 12h16M4 18h16"/>',
    'x': '<path d="M18 6 6 18M6 6l12 12"/>',
    'eye': '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    'eye-off': '<path d="m3 3 18 18"/><path d="M10.6 5.1A10.7 10.7 0 0 1 12 5c6.5 0 10 7 10 7a17.6 17.6 0 0 1-3.2 4.2M6.6 6.6A17.4 17.4 0 0 0 2 12s3.5 7 10 7a9.7 9.7 0 0 0 5.4-1.6"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/>',
    'copy': '<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/>',
    'repeat': '<path d="m17 2 4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="m7 22-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/>',
    'alert': '<path d="M10.3 3.9 2.4 18a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
    'check': '<path d="m5 12 5 5 9-10"/>',
    'check-circle': '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
    'info': '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
    'sparkles': '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/><path d="M19 3v4M17 5h4"/>',
    'more': '<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>',
    'trash': '<path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M19 6l-1 14H6L5 6"/>',
    'edit': '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
    'arrow-right': '<path d="M5 12h14M13 5l7 7-7 7"/>',
    'arrow-left': '<path d="M19 12H5M11 5l-7 7 7 7"/>',
    'lock': '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    'shield': '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    'send': '<path d="M22 2 11 13"/><path d="M22 2 15 22l-4-9-9-4z"/>',
    'flag': '<path d="M5 22V4"/><path d="M5 4h12l-2 4 2 4H5"/>',
    'layout': '<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>',
    'inbox': '<path d="M22 12h-6l-2 3h-4l-2-3H2"/><path d="M5.5 5h13L22 12v6a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2v-6z"/>',
    'link': '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>',
    'grid': '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
    'target': '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
}


def icon(name, size=18, label=''):
    """SVG ikon. Tanpa `label` ikon dianggap dekoratif (disembunyikan dari screen reader)."""
    a11y = f'role="img" aria-label="{e(label)}"' if label else 'aria-hidden="true"'
    return (f'<svg class="icon" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
            f'{a11y}>{ICONS[name]}</svg>')


def logo_mark(size=28):
    """Kepala kucing, diambil dari huruf 'a' pada logo ANTI MATIL."""
    return (f'<svg class="logo-mark" width="{size}" height="{size}" viewBox="0 0 32 32" aria-hidden="true">'
            '<path fill="currentColor" d="M5 27c-2.2.3-3.4-1.4-3.2-4.4.4-5.6 2.6-10.6 6.3-16.1 1.2-1.8 3-1.9 4.3-.2'
            'l1.3 1.8h4.6l1.3-1.8c1.3-1.7 3.1-1.6 4.3.2 3.7 5.5 5.9 10.5 6.3 16.1.2 3-1 4.7-3.2 4.4'
            '-7.4-1.3-14.6-1.3-22 0z"/>'
            '<rect x="10" y="14" width="3.2" height="6" rx="1.6" fill="var(--logo-eye, #fff)"/>'
            '<rect x="18.8" y="14" width="3.2" height="6" rx="1.6" fill="var(--logo-eye, #fff)"/></svg>')


LOGO_URL = '/static/Anti%20Matil%20Cat%20Logo%20(2).png'


def brand(href='/'):
    """Wordmark asli ANTI MATIL (logo PNG dari tim), seperti di aplikasi versi awal."""
    return (f'<a class="brand" href="{href}" aria-label="ANTI MATIL, ke beranda">'
            f'<img class="brand-wordmark" src="{LOGO_URL}" alt="ANTI MATIL" width="132" height="44"></a>')


# ---------------------------------------------------------------------------
# Cungpruy: maskot kucing asli ANTI MATIL (templates/layout.html, commit 41d1127)
# ---------------------------------------------------------------------------

# Pilihan warna bulu & kalung kucing (harmonis dengan palet editorial ANTI MATIL).
CAT_COLORS = {
    'oren':     ('Oren',     '#FCE6B7'),
    'tuxedo':   ('Tuxedo',   '#5D4C46'),
    'abu':      ('Abu',      '#C8CED6'),
    'putih':    ('Salju',    '#FAF8EE'),
    'cokelat':  ('Moka',     '#CFA584'),
    'matcha':   ('Matcha',   '#D7D4B1'),
    'stroberi': ('Sakura',   '#F6D3CC'),
}

# Isi SVG memakai CSS variables agar warna kucing bisa dikustomisasi secara real-time.
CUNGPRUY_SVG_INNER = (
    '<!-- Ekor belang bergoyang -->'
    '<g class="cat-tail">'
    '<path d="M87 92C105 90 112 75 105 63C101 56 93 59 95 66" stroke="#513229" stroke-width="10.5" stroke-linecap="round"/>'
    '<path d="M87 92C105 90 112 75 105 63C101 56 93 59 95 66" stroke="var(--cat-fur, #FCE6B7)" stroke-width="5.5" stroke-linecap="round"/>'
    '<path d="M104 68L99 70M105 77L100 77" stroke="var(--cat-stripe, #E5A76C)" stroke-width="2.6" stroke-linecap="round"/>'
    '</g>'
    '<!-- Badan bulat + dada putih -->'
    '<ellipse cx="58" cy="92" rx="31" ry="22" fill="var(--cat-fur, #FCE6B7)" stroke="#513229" stroke-width="3.2"/>'
    '<ellipse cx="58" cy="96" rx="18" ry="15" fill="var(--cat-belly, #FAF8EE)"/>'
    '<!-- Kalung + lonceng emas -->'
    '<path d="M36 79C46 86 70 86 80 79L77 86C67 92 49 92 39 86L36 79Z" fill="var(--cat-collar, #D8EBF9)" stroke="#513229" stroke-width="2.6" stroke-linejoin="round"/>'
    '<circle cx="58" cy="90" r="5.2" fill="var(--cat-bell, #F2C96B)" stroke="#513229" stroke-width="2.4"/>'
    '<circle cx="58" cy="91.2" r="1.3" fill="#513229"/>'
    '<!-- Kepala Cungpruy -->'
    '<g class="cat-head">'
    '<!-- Telinga kiri & kanan -->'
    '<g class="cat-ear-l">'
    '<path d="M29 50L25 21L48 37Z" fill="var(--cat-fur, #FCE6B7)" stroke="#513229" stroke-width="3.2" stroke-linejoin="round"/>'
    '<path d="M32 45L30 29L42 38Z" fill="var(--cat-ear-in, #F2B894)"/>'
    '</g>'
    '<g class="cat-ear-r">'
    '<path d="M87 50L91 21L68 37Z" fill="var(--cat-fur, #FCE6B7)" stroke="#513229" stroke-width="3.2" stroke-linejoin="round"/>'
    '<path d="M84 45L86 29L74 38Z" fill="var(--cat-ear-in, #F2B894)"/>'
    '</g>'
    '<!-- Wajah -->'
    '<ellipse cx="58" cy="57" rx="31" ry="26" fill="var(--cat-fur, #FCE6B7)" stroke="#513229" stroke-width="3.2"/>'
    '<!-- Bagian moncong & pipi bawah -->'
    '<path d="M31 64C39 62 47 56 58 50C69 56 77 62 85 64C81 76 71 81 58 81C45 81 35 76 31 64Z" fill="var(--cat-belly, #FAF8EE)"/>'
    '<!-- Garis belang tabby di dahi & samping pipi -->'
    '<path d="M58 32.5V41M51 34.5L53 41M65 34.5L63 41" stroke="var(--cat-stripe, #E5A76C)" stroke-width="3" stroke-linecap="round"/>'
    '<path d="M28 54L36 55.5M29 60L36 60.5M88 54L80 55.5M87 60L80 60.5" stroke="var(--cat-stripe, #E5A76C)" stroke-width="2.6" stroke-linecap="round"/>'
    '<!-- Pipi merona -->'
    '<ellipse class="cat-blush" cx="38" cy="64" rx="5.5" ry="3.2" fill="#F2AE93"/>'
    '<ellipse class="cat-blush" cx="78" cy="64" rx="5.5" ry="3.2" fill="#F2AE93"/>'
    '<!-- Ekspresi 1 (Default): Mata mengikuti kursor + berkedip -->'
    '<g class="cat-eyes-open">'
    '<circle cx="45" cy="56" r="5.3" fill="#FAF8EE" stroke="#513229" stroke-width="2.3"/>'
    '<circle id="cat-pupil-l" cx="45" cy="56" r="2.8" fill="#513229"/>'
    '<circle cx="71" cy="56" r="5.3" fill="#FAF8EE" stroke="#513229" stroke-width="2.3"/>'
    '<circle id="cat-pupil-r" cx="71" cy="56" r="2.8" fill="#513229"/>'
    '</g>'
    '<!-- Ekspresi 2 (Elus Happy): Mata menyipit senang ^ ^ -->'
    '<g class="cat-eyes-happy">'
    '<path d="M39 57C41 51.5 49 51.5 51 57" stroke="#513229" stroke-width="2.8" stroke-linecap="round"/>'
    '<path d="M65 57C67 51.5 75 51.5 77 57" stroke="#513229" stroke-width="2.8" stroke-linecap="round"/>'
    '</g>'
    '<!-- Ekspresi 3 (Sparkle Excited): Mata berbinar ★ ★ -->'
    '<g class="cat-eyes-star">'
    '<path d="M45 50.5L46.7 54.3L50.8 56L46.7 57.7L45 61.5L43.3 57.7L39.2 56L43.3 54.3L45 50.5Z" fill="#513229"/>'
    '<path d="M71 50.5L72.7 54.3L76.8 56L72.7 57.7L71 61.5L69.3 57.7L65.2 56L69.3 54.3L71 50.5Z" fill="#513229"/>'
    '</g>'
    '<!-- Ekspresi 4 (Geli / Manja): Mata > < -->'
    '<g class="cat-eyes-shy">'
    '<path d="M40 53L48 56.5L40 60" stroke="#513229" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round"/>'
    '<path d="M76 53L68 56.5L76 60" stroke="#513229" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round"/>'
    '</g>'
    '<!-- Ekspresi 5 (Marah / Ngambek: mata tetap melotot + alis marah tebal menukik di atas mata + urat marah) -->'
    '<g class="cat-eyes-grumpy">'
    '<path d="M38.5 49.8L52 53.8L52 48.5L38.5 48.5Z" fill="var(--cat-fur, #FCE6B7)"/>'
    '<path d="M77.5 49.8L64 53.8L64 48.5L77.5 48.5Z" fill="var(--cat-fur, #FCE6B7)"/>'
    '<path d="M39 50.5L51.5 53.8" stroke="#513229" stroke-width="2.4" stroke-linecap="round"/>'
    '<path d="M77 50.5L64.5 53.8" stroke="#513229" stroke-width="2.4" stroke-linecap="round"/>'
    '<path d="M36.5 44.2L53 49.4" stroke="#513229" stroke-width="3.8" stroke-linecap="round"/>'
    '<path d="M79.5 44.2L63 49.4" stroke="#513229" stroke-width="3.8" stroke-linecap="round"/>'
    '<path class="cat-anger-mark" d="M87 26C90 26 91 27 91 30M97 26C94 26 93 27 93 30M87 34C90 34 91 33 91 30M97 34C94 34 93 33 93 30" stroke="#C94A38" stroke-width="2.4" stroke-linecap="round"/>'
    '</g>'
    '<!-- Hidung & mulut kucing -->'
    '<path d="M55.5 62.5L60.5 62.5L58 65.5Z" fill="#513229"/>'
    '<path class="cat-mouth-normal" d="M53 67.5C55 70 57.5 68.5 58 66.5C58.5 68.5 61 70 63 67.5" stroke="#513229" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>'
    '<path class="cat-mouth-open" d="M54 67C55.5 72.5 60.5 72.5 62 67Z" fill="#E89A84" stroke="#513229" stroke-width="2" stroke-linejoin="round"/>'
    '<path class="cat-mouth-grumpy" d="M51.5 70.5C54.5 66 61.5 66 64.5 70.5C61.5 72 54.5 72 51.5 70.5Z" fill="#E89A84" stroke="#513229" stroke-width="2.2" stroke-linejoin="round"/>'
    '</g>'
    '<!-- Cakar putih kecil -->'
    '<ellipse cx="44" cy="107" rx="7.5" ry="5" fill="var(--cat-belly, #FAF8EE)" stroke="#513229" stroke-width="2.6"/>'
    '<ellipse cx="72" cy="107" rx="7.5" ry="5" fill="var(--cat-belly, #FAF8EE)" stroke="#513229" stroke-width="2.6"/>'
)

def cat_color_swatches(selected='oren', cls='cat-swatches'):
    """Baris pilihan warna kucing berbentuk lingkaran warna yang bisa diklik."""
    selected = selected if selected in CAT_COLORS else 'oren'
    items = ''
    for key, (label, swatch_hex) in CAT_COLORS.items():
        checked = ' checked' if key == selected else ''
        items += (
            f'<label class="cat-swatch" title="{e(label)}">'
            f'<input type="radio" name="cat_color" value="{e(key)}" data-cat-color-pick="{e(key)}"{checked}>'
            f'<span class="cat-swatch-dot" style="--swatch:{swatch_hex}" aria-label="{e(label)}"></span>'
            '</label>'
        )
    return f'<div class="{cls}" role="radiogroup" aria-label="Pilih warna kucing">{items}</div>'

CAT_EXPRESSIONS = ('happy', 'star', 'shy')


def cungpruy_svg(svg_class='cat-svg', with_ids=True):
    """SVG Cungpruy. Hanya widget utama yang memakai id pupil (dipakai static/mascot.js)."""
    inner = CUNGPRUY_SVG_INNER
    if not with_ids:
        inner = (inner.replace('id="cat-pupil-l"', 'class="cat-pupil"')
                      .replace('id="cat-pupil-r"', 'class="cat-pupil"'))
    return (f'<svg class="{svg_class}" viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" '
            f'aria-hidden="true">{inner}</svg>')


def cat_mini(expr='', size=96, label='Cungpruy, maskot ANTI MATIL'):
    """Cungpruy kecil untuk ilustrasi (empty state, hero, hasil analisis).

    `expr`: '' (mata mengikuti kursor), 'happy', 'star', atau 'shy'.
    Bisa diklik untuk berganti ekspresi (static/app.js).
    """
    expr = expr if expr in CAT_EXPRESSIONS else ''
    cls = f' expr-{expr}' if expr else ''
    return (f'<button type="button" class="cat-mini{cls}" data-cat-mini data-base-expr="{expr}" '
            f'style="--cat-size:{int(size)}px" aria-label="{e(label)}" title="Klik Cungpruy!">'
            f'{cungpruy_svg("cat-mini-svg", with_ids=False)}</button>')


def cat_say(lines, mood='ok', expr=''):
    """Pesan kontekstual untuk widget Cungpruy dari halaman yang sedang dibuka.

    Hanya boleh berisi data yang memang sudah tampil di halaman itu (privasi).
    static/app.js memindahkannya ke balon Cungpruy sebelum static/mascot.js berjalan.
    """
    lines = [str(x) for x in lines if x]
    if not lines:
        return ''
    return (f'<div hidden data-cat-say="{e(json.dumps(lines, ensure_ascii=False))}" '
            f'data-cat-mood="{"warn" if mood == "warn" else "ok"}" data-cat-expr="{e(expr)}"></div>')


DEFAULT_CAT_TIPS = [
    'Meow~ Cungpruy siap nemenin proyek kelompokmu!',
    'Kalau ada yang overload, cek tab Fairness lalu pakai Auto-Balance ya!',
    'Isi My Calendar dan konfirmasi minggu ini biar rapat gampang dicari.',
    'Bobot kesulitan: Easy 1.0×, Medium 1.5×, Hard 2.0×. Adil itu terukur!',
    'Klik aku kapan aja kalau butuh semangat ngerjain proyek!',
]


def mascot_widget(greeting=None, tips=None, mood='ok', cat_name='Cungpruy', cat_color='oren', csrf=None):
    """Widget maskot kucing interaktif yang dikendalikan static/mascot.js."""
    cat_name = (cat_name or 'Cungpruy').strip() or 'Cungpruy'
    cat_color = cat_color if cat_color in CAT_COLORS else 'oren'
    if tips is None:
        tips = [f'Meow~ {cat_name} siap nemenin proyek kelompokmu!'] + DEFAULT_CAT_TIPS[1:]
    else:
        tips = list(tips)
    greeting = greeting or tips[0]

    swatches = cat_color_swatches(cat_color)
    if csrf:
        rename_form = (
            f'<form id="cat-rename-form" class="cat-rename-form is-hidden" method="post" action="/cat/rename">'
            f'<input type="hidden" name="csrf" value="{e(csrf)}">'
            '<div class="cat-rename-row">'
            f'<input id="cat-rename-input" type="text" name="cat_name" value="{e(cat_name)}" '
            'maxlength="24" required placeholder="Nama kucing…" aria-label="Nama kucing">'
            '<button type="submit" class="cat-action-btn is-pet">Simpan</button></div>'
            f'{swatches}</form>'
        )
        signed_attr = ' data-signed="1"'
    else:
        rename_form = (
            '<form id="cat-rename-form" class="cat-rename-form is-hidden">'
            '<div class="cat-rename-row">'
            f'<input id="cat-rename-input" type="text" name="cat_name" value="{e(cat_name)}" '
            'maxlength="24" required placeholder="Nama kucing…" aria-label="Nama kucing">'
            '<button type="submit" class="cat-action-btn is-pet">Simpan</button></div>'
            f'{swatches}</form>'
        )
        signed_attr = ''

    return (
        f'<aside id="cat-mascot" class="cat-mascot mood-{"warn" if mood == "warn" else "ok"}" '
        f'data-cat-name="{e(cat_name)}" data-cat-color="{e(cat_color)}"{signed_attr} '
        f'data-tips="{e(json.dumps(tips, ensure_ascii=False))}" aria-label="Maskot Kucing {e(cat_name)} ANTI MATIL">'
        '<div id="cat-bubble" class="cat-bubble"><div class="cat-bubble-head">'
        '<div class="cat-bubble-head-left">'
        f'<span id="cat-name-label" class="cat-name-tag">{e(cat_name)} &bull; PENJAGA TIM</span>'
        f'<button type="button" id="cat-rename-btn" class="cat-rename-btn" title="Ubah nama &amp; warna kucing" aria-label="Ubah nama dan warna kucing">{icon("edit", 12)}</button>'
        '</div>'
        '<button type="button" id="cat-close-btn" class="cat-close" title="Tutup balon" aria-label="Tutup balon">&times;</button></div>'
        f'{rename_form}'
        f'<div id="cat-msg" class="cat-msg" aria-live="polite">{e(greeting)}</div>'
        '<div class="cat-bubble-actions">'
        '<button type="button" id="cat-pet-btn" class="cat-action-btn is-pet">Elus (<span id="cat-pet-count">0</span>)</button>'
        '<button type="button" id="cat-tip-btn" class="cat-action-btn">Tips Tim</button></div></div>'
        '<div class="cat-stage"><div id="cat-particles" class="cat-particles" aria-hidden="true"></div>'
        f'<button type="button" id="cat-avatar-btn" class="cat-avatar-btn" title="Klik untuk mengelus {e(cat_name)}!" '
        f'aria-label="Elus {e(cat_name)}">'
        f'{cungpruy_svg()}</button></div></aside>')


# ---------------------------------------------------------------------------
# Avatar
# ---------------------------------------------------------------------------

# Palet anggota asli (static/style.css .mc-0 … .mc-5) + dua pastel serumpun.
AVATAR_COLORS = ['#D8EBF9', '#D7D4B1', '#EDD5C5', '#D5E4D6', '#E7D8E6', '#E9DEC5', '#FCE6B7', '#DCE3EE']


def color_for(text):
    """Warna yang selalu sama untuk teks yang sama (tidak acak setiap reload)."""
    number = int(hashlib.md5(str(text).encode()).hexdigest(), 16)
    return AVATAR_COLORS[number % len(AVATAR_COLORS)]


def project_color(project_id):
    """Project berurutan mendapat warna berbeda."""
    return AVATAR_COLORS[(int(project_id) * 5) % len(AVATAR_COLORS)]


def avatar(name, size='md'):
    shown = display_name(name)
    return (f'<span class="avatar avatar-{size}" style="--avatar:{color_for(shown)}" title="{e(shown)}">'
            f'{e(initials(shown))}</span>')


def avatar_stack(names, limit=4):
    names = list(names)
    html = ''.join(avatar(n, 'sm') for n in names[:limit])
    if len(names) > limit:
        html += f'<span class="avatar avatar-sm avatar-more">+{len(names) - limit}</span>'
    return f'<span class="avatar-stack">{html}</span>'


# ---------------------------------------------------------------------------
# Elemen dasar: badge, tombol, form
# ---------------------------------------------------------------------------

def badge(text, tone='neutral', icon_name=None):
    ic = icon(icon_name, 14) if icon_name else ''
    return f'<span class="badge badge-{tone}">{ic}{e(text)}</span>'


STATUS_TONES = {'To Do': 'neutral', 'In Progress': 'accent', 'Done': 'success'}
DIFFICULTY_TONES = {'Easy': 'success', 'Medium': 'warning', 'Hard': 'danger'}


def status_badge(status):
    return badge(status, STATUS_TONES.get(status, 'neutral'))


def difficulty_badge(difficulty):
    return badge(difficulty, DIFFICULTY_TONES.get(difficulty, 'neutral'))


def button(text, kind='primary', icon_name=None, attrs='', button_type='submit'):
    ic = icon(icon_name, 16) if icon_name else ''
    return f'<button type="{button_type}" class="btn btn-{kind}" {attrs}>{ic}<span>{e(text)}</span></button>'


def link_button(text, href, kind='secondary', icon_name=None, attrs=''):
    ic = icon(icon_name, 16) if icon_name else ''
    return f'<a class="btn btn-{kind}" href="{e(href)}" {attrs}>{ic}<span>{e(text)}</span></a>'


def icon_button(icon_name, label, attrs='', button_type='button', kind='ghost'):
    return (f'<button type="{button_type}" class="btn btn-{kind} btn-icon" aria-label="{e(label)}" '
            f'title="{e(label)}" {attrs}>{icon(icon_name, 18)}</button>')


def field(label, name, kind='text', value='', extra='', hint='', field_id=''):
    hint_html = f'<small class="hint">{e(hint)}</small>' if hint else ''
    id_attr = f' id="{e(field_id)}"' if field_id else ''
    return (f'<label class="field"><span class="field-label">{e(label)}</span>'
            f'<input name="{name}" type="{kind}" value="{e(value)}"{id_attr} {extra}>{hint_html}</label>')


def password_field(label, name='password', extra='', hint=''):
    """Input password dengan tombol tampilkan/sembunyikan (lihat static/app.js)."""
    hint_html = f'<small class="hint">{e(hint)}</small>' if hint else ''
    return (f'<label class="field"><span class="field-label">{e(label)}</span>'
            f'<span class="input-group"><input name="{name}" type="password" {extra}>'
            f'<button type="button" class="input-addon" data-toggle-password aria-label="Tampilkan password">'
            f'{icon("eye", 18)}</button></span>{hint_html}</label>')


def textarea(label, name, value='', extra='', hint=''):
    hint_html = f'<small class="hint">{e(hint)}</small>' if hint else ''
    return (f'<label class="field"><span class="field-label">{e(label)}</span>'
            f'<textarea name="{name}" rows="3" {extra}>{e(value)}</textarea>{hint_html}</label>')


def select(label, name, options, selected=None, extra=''):
    """`options` adalah daftar pasangan (value, teks yang ditampilkan)."""
    items = ''
    for value, text in options:
        chosen = ' selected' if str(value) == str(selected) else ''
        items += f'<option value="{e(value)}"{chosen}>{e(text)}</option>'
    label_html = f'<span class="field-label">{e(label)}</span>' if label else ''
    return f'<label class="field">{label_html}<select name="{name}" {extra}>{items}</select></label>'


def hidden(name, value):
    return f'<input type="hidden" name="{name}" value="{e(value)}">'


# ---------------------------------------------------------------------------
# Komponen tata letak
# ---------------------------------------------------------------------------

def card(title='', body='', action='', subtitle='', cls='', icon_name=None):
    head = ''
    if title or action:
        ic = f'<span class="card-icon">{icon(icon_name, 18)}</span>' if icon_name else ''
        sub = f'<p class="card-subtitle">{subtitle}</p>' if subtitle else ''
        head = (f'<div class="card-head"><div class="card-title">{ic}<div><h2>{e(title)}</h2>{sub}</div></div>'
                f'{f"<div class=card-action>{action}</div>" if action else ""}</div>')
    return f'<section class="card {cls}">{head}{body}</section>'


def stat(label, value, hint='', icon_name=None, tone='accent'):
    ic = f'<span class="stat-icon tone-{tone}">{icon(icon_name, 18)}</span>' if icon_name else ''
    hint_html = f'<span class="stat-hint">{hint}</span>' if hint else ''
    return (f'<div class="stat">{ic}<div><span class="stat-label">{e(label)}</span>'
            f'<strong class="stat-value">{e(value)}</strong>{hint_html}</div></div>')


def progress(pct, tone='accent', label=''):
    pct = max(0, min(100, float(pct or 0)))
    aria = e(label or f'{pct:.0f}%')
    return (f'<div class="progress tone-{tone}" role="progressbar" aria-valuemin="0" aria-valuemax="100" '
            f'aria-valuenow="{pct:.0f}" aria-label="{aria}"><span style="width:{pct:.1f}%"></span></div>')


def ring(pct, size=56, tone='accent', label=''):
    """Lingkaran progres kecil (SVG). `pct` 0-100."""
    pct = max(0, min(100, float(pct or 0)))
    radius = 15.9155  # keliling = 100, jadi panjang garis = persen
    text = label if label else f'{pct:.0f}%'
    return (f'<div class="ring tone-{tone}" style="width:{size}px;height:{size}px">'
            f'<svg viewBox="0 0 36 36" aria-hidden="true"><circle cx="18" cy="18" r="{radius}" class="ring-track"/>'
            f'<circle cx="18" cy="18" r="{radius}" class="ring-value" stroke-dasharray="{pct:.1f} 100"/></svg>'
            f'<span>{e(text)}</span></div>')


def empty_state(icon_name, title, text, action='', expr=''):
    """Keadaan kosong ditemani Cungpruy. `icon_name` tetap diterima agar pemanggil lama tidak berubah."""
    return (f'<div class="empty">{cat_mini(expr, 84)}'
            f'<h3>{e(title)}</h3><p>{e(text)}</p>{action}</div>')


def alert(message, tone='danger', icon_name='alert'):
    return f'<div class="alert alert-{tone}" role="alert">{icon(icon_name, 18)}<span>{e(message)}</span></div>'


def tip(text):
    """Ikon info kecil dengan tooltip penjelasan (hover atau fokus keyboard)."""
    return (f'<span class="tip" tabindex="0" aria-label="{e(text)}">{icon("info", 15)}'
            f'<span class="tip-text" role="tooltip">{e(text)}</span></span>')


def modal(modal_id, title, body, subtitle=''):
    """Dialog modal. Dibuka oleh tombol dengan atribut data-open="modal_id" (static/app.js)."""
    sub = f'<p class="card-subtitle">{e(subtitle)}</p>' if subtitle else ''
    return (f'<dialog class="modal" id="{e(modal_id)}" aria-labelledby="{e(modal_id)}-title">'
            f'<div class="modal-head"><div><h2 id="{e(modal_id)}-title">{e(title)}</h2>{sub}</div>'
            f'{icon_button("x", "Tutup", "data-close")}</div><div class="modal-body">{body}</div></dialog>')


def open_button(modal_id, text, kind='primary', icon_name='plus'):
    return button(text, kind, icon_name, f'data-open="{e(modal_id)}"', button_type='button')


def page_header(title, subtitle='', actions='', eyebrow=''):
    eyebrow_html = f'<p class="eyebrow">{e(eyebrow)}</p>' if eyebrow else ''
    sub = f'<p class="page-subtitle">{subtitle}</p>' if subtitle else ''
    acts = f'<div class="page-actions">{actions}</div>' if actions else ''
    return f'<header class="page-header"><div>{eyebrow_html}<h1>{e(title)}</h1>{sub}</div>{acts}</header>'


def table(headers, rows, cls=''):
    """Tabel sederhana. Isi `rows` sudah berupa HTML (sudah di-escape oleh pemanggil)."""
    head = ''.join(f'<th scope="col">{h}</th>' for h in headers)
    body = ''.join('<tr>' + ''.join(f'<td>{cell}</td>' for cell in row) + '</tr>' for row in rows)
    return f'<div class="table-wrap"><table class="{cls}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def toast(message):
    if not message:
        return ''
    return (f'<div class="toast" role="status" data-toast>{icon("check-circle", 18)}<span>{e(message)}</span>'
            f'{icon_button("x", "Tutup notifikasi", "data-toast-close")}</div>')


# ---------------------------------------------------------------------------
# Kerangka halaman (layout)
# ---------------------------------------------------------------------------

FOOTER = ('<footer class="app-footer">ANTI MATIL &middot; Kerja bareng, bagi beban dengan adil &middot; '
          'Easy 1.0&times; &middot; Medium 1.5&times; &middot; Hard 2.0&times;</footer>')


def document(title, body, body_class='', cat_name='Cungpruy', cat_color='oren', csrf=None):
    # Urutan script penting: app.js (memindahkan pesan halaman ke balon maskot) lalu mascot.js.
    cat_color = cat_color if cat_color in CAT_COLORS else 'oren'
    classes = f'{body_class} cat-theme-{cat_color}'.strip()
    return ('<!doctype html><html lang="id"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{e(title)} · ANTI MATIL</title>'
            '<meta name="theme-color" content="#F4F1E2">'
            f'<link rel="icon" href="{LOGO_URL}">'
            '<link rel="stylesheet" href="/static/workspace.css"><link rel="stylesheet" href="/static/mascot.css">'
            '<script src="/static/app.js" defer></script><script src="/static/mascot.js" defer></script></head>'
            f'<body class="{classes}">{body}{mascot_widget(cat_name=cat_name, cat_color=cat_color, csrf=csrf)}</body></html>')


PERSONAL_NAV = [
    ('dashboard', '/', 'home', 'Dashboard'),
    ('projects', '/projects', 'folder', 'My Projects'),
    ('tasks', '/my-tasks', 'check-square', 'My Tasks'),
    ('calendar', '/calendar', 'calendar', 'My Calendar'),
    ('settings', '/settings', 'settings', 'Settings'),
]


def nav_link(href, content, is_active, cls='nav-item'):
    current = ' aria-current="page"' if is_active else ''
    return f'<a class="{cls}" href="{href}"{current}>{content}</a>'


def layout(title, body, user, csrf, projects, active='', message=''):
    """Kerangka aplikasi setelah login: sidebar + area konten."""
    personal = ''.join(nav_link(href, icon(ic) + f'<span>{label}</span>', active == key)
                       for key, href, ic, label in PERSONAL_NAV)
    project_links = ''
    for p in projects:
        dot = f'<span class="dot" style="--dot:{project_color(p["id"])}"></span>'
        project_links += nav_link(f'/p/{p["id"]}', dot + f'<span class="truncate">{e(p["title"])}</span>',
                                  active == f'p:{p["id"]}')
    if not project_links:
        project_links = '<p class="nav-empty">Belum ada project.</p>'
    sidebar = (
        '<aside class="sidebar" id="sidebar" aria-label="Navigasi utama">'
        f'<div class="sidebar-top">{brand()}'
        f'{icon_button("x", "Tutup menu", "data-nav-close", kind="ghost nav-close")}</div>'
        f'<nav class="nav-group" aria-label="Personal"><p class="nav-label">Personal</p>{personal}</nav>'
        '<nav class="nav-group nav-projects" aria-label="Projects"><p class="nav-label">Projects'
        f'<a class="nav-add" href="/projects?new=1" aria-label="Buat project baru" title="Buat project baru">{icon("plus", 15)}</a></p>'
        f'{project_links}</nav>'
        f'<div class="sidebar-user">{avatar(user["name"])}<div class="truncate"><strong class="truncate">{e(user["name"])}</strong>'
        f'<small class="truncate">{e(user["email"])}</small></div>'
        f'<form method="post" action="/logout"><input type="hidden" name="csrf" value="{e(csrf)}">'
        f'{icon_button("logout", "Keluar", button_type="submit")}</form></div>'
        '</aside><div class="sidebar-backdrop" data-nav-close></div>'
    )
    topbar = (f'<header class="topbar">{icon_button("menu", "Buka menu", "data-nav-open")}{brand()}'
              f'{avatar(user["name"], "sm")}</header>')
    shell = (f'<a class="skip-link" href="#main">Lewati ke konten</a><div class="app">{sidebar}'
             f'<div class="main-wrap">{topbar}<main id="main" class="main" tabindex="-1">{body}{FOOTER}</main></div></div>'
             f'{toast(message)}')
    cat_name = user['cat_name'] if 'cat_name' in user.keys() and user['cat_name'] else 'Cungpruy'
    cat_color = user['cat_color'] if 'cat_color' in user.keys() and user['cat_color'] in CAT_COLORS else 'oren'
    return document(title, shell, 'signed', cat_name=cat_name, cat_color=cat_color, csrf=csrf)


def guest_layout(title, body, message=''):
    """Kerangka untuk pengunjung yang belum login (landing, login, daftar)."""
    return document(title, f'<a class="skip-link" href="#main">Lewati ke konten</a>'
                           f'<main id="main" tabindex="-1">{body}</main>{toast(message)}', 'guest')
