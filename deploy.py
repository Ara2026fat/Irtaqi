#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
‫نشرُ ارتقِ على GitHub Pages.

‫الملفُّ المبنيُّ IRTAQI.html قائمٌ بنفسه: يعمل من file:// بلا خادمٍ ولا شبكة،
‫ولذلك يحمل بيانَ التطبيق (manifest) مضمَّنًا كـ data: ولا يسجّل عاملَ خدمة.
‫أمّا على Pages فنريد ثلاثةَ أشياءَ زائدة:

  ١) بيانًا خارجيًّا فيه أيقونات، إذ لا يَعرض أندرويد «تثبيتَ التطبيق» لبيانٍ
     ‫بلا أيقونة، وبيانُ data: لا يَقبل أيقوناتٍ نسبيّة.
  ٢) أيقونةَ شاشةِ البداية في iOS (apple-touch-icon).
  ٣) تسجيلَ عاملِ الخدمة ليعمل التطبيق دون اتصال ويقبل التثبيت.

‫فهذا السِّكريبت يأخذ الملفَّ القائمَ بنفسه ويُخرج index.html الخاصَّ بالنشر.
‫لا يُعدَّل index.html باليد — يُعاد توليدُه:

    python3 deploy.py ../irtaqi/IRTAQI.html
"""

import pathlib
import re
import sys
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ‫يُستبدَل بيانُ data: ببيانٍ خارجيٍّ ذي أيقونات.
MANIFEST_RE = re.compile(
    r'<link rel="manifest" href=\'data:application/manifest\+json,[^\']*\'>'
)
MANIFEST_NEW = (
    '<link rel="manifest" href="./manifest.json">\n'
    '<link rel="apple-touch-icon" href="./icon-192.png">'
)

# ‫يُسجَّل عاملُ الخدمة بعد الإقلاع، لا قبله: الإقلاعُ لا يَنتظر الشبكة.
SW_ANCHOR = '</body>\n</html>'
SW_SNIPPET = """<script>
/* عاملُ الخدمة — للعملِ دون اتصالٍ وقَبولِ التثبيت. يُضيفه deploy.py، وليس
   في الملفِّ القائمِ بنفسه لأنّ file:// لا يَسمح بعاملِ خدمةٍ أصلًا. */
if ('serviceWorker' in navigator) {
  window.addEventListener('load', function () {
    navigator.serviceWorker.register('./sw.js').catch(function () {});
  });
}
</script>
</body>
</html>"""


BUILD_RE = re.compile(r'window\.__BUILD=\{v:"([^"]+)"')
CACHE_RE = re.compile(r"(const CACHE_NAME = ')[^']*(')")


def stamp(html: str) -> None:
    """‫يَنقل رقمَ النسخة من الملفِّ المبنيِّ إلى اسم مخزن sw.js."""
    m = BUILD_RE.search(html)
    sw = HERE / 'sw.js'
    if not m or not sw.is_file():
        return
    want = 'irtaqi-cache-v' + m.group(1)
    txt = sw.read_text(encoding='utf-8')
    new, n = CACHE_RE.subn(lambda x: x.group(1) + want + x.group(2), txt, count=1)
    if n and new != txt:
        sw.write_text(new, encoding='utf-8')
        print('sw.js  · المخزن %s' % want)


def main() -> int:
    src = Path(sys.argv[1] if len(sys.argv) > 1 else HERE.parent / 'irtaqi' / 'IRTAQI.html')
    if not src.is_file():
        print('لم أجد الملفَّ المبنيّ: %s' % src)
        return 1

    html = src.read_text(encoding='utf-8')

    html, n = MANIFEST_RE.subn(MANIFEST_NEW, html, count=1)
    if n != 1:
        print('لم أجد بيانَ data: في الملفّ — تغيّرت بنيةُ الرأس، فأوقفتُ النشر.')
        return 1

    if SW_ANCHOR not in html:
        print('لم أجد خاتمةَ الملفّ — أوقفتُ النشر.')
        return 1
    html = html.replace(SW_ANCHOR, SW_SNIPPET, 1)

    # ‫اسمُ المُخرَجِ وسيطٌ ثانٍ اختياريّ: كان مثبَّتًا على index.html وحدَه،
    # ‫فكان ملفُّ التجربة skin.html يُنسَخ باليدِ مرّةً ثمّ يُنسى — فيَفحصه
    # ‫صاحبُه وهو بناءٌ قديمٌ لا تَبلغه الإصلاحات. والنسيانُ لا يُعالَج
    # ‫بالتذكّرِ بل بإزالةِ الخطوةِ التي تُنسى.
    # ‫رقمُ المخزنِ المؤقّتِ يُؤخَذ من رقم النسخة، لا يُكتَب بيد.
    # ‫كان يُرفَع بـsed في سطرٍ منفصل، وخطوةٌ منفصلةٌ تُنسى: فتُنشَر نسخةٌ
    # ‫جديدةٌ باسم مخزنٍ قديمٍ فلا يَرى أحدٌ منها شيئًا. وما يُنسى يُزال
    # ‫لا يُتذكَّر.
    stamp(html)

    out = HERE / (sys.argv[2] if len(sys.argv) > 2 else 'index.html')
    out.write_text(html, encoding='utf-8')
    print('كُتب %s — %.1f م.ب' % (out.name, out.stat().st_size / 1048576))
    return 0



# ══ توليدُ دالّةِ الصفحاتِ من العامل ═══════════════════════════════
# المصدرُ واحدٌ هو ‎api/worker.js‎، والدالّةُ مولَّدةٌ منه في كلِّ نشر،
# فلا يَفترقان ولا يُحرَّر المولَّدُ بيد.
def gen_function():
    src = pathlib.Path('api/worker.js')
    if not src.exists():
        return
    out = pathlib.Path('functions/api/[[path]].js')
    out.parent.mkdir(parents=True, exist_ok=True)
    body = src.read_text().replace('export default {', 'const WORKER = {', 1)
    head = ('/* مولَّدٌ من api/worker.js بيدِ deploy.py — لا يُحرَّر ههنا.\n'
            '   وهو دالّةُ صفحاتٍ لا عاملًا مستقلًّا لتَركب في الحزمةِ\n'
            '   التي تُرفَع باليد، بلا wrangler ولا مستودع. */\n')
    tail = ('\n\nexport async function onRequest(ctx) {\n'
            '  return WORKER.fetch(ctx.request, ctx.env);\n}\n')
    out.write_text(head + body + tail)
    print('  functions/api/[[path]].js  ← api/worker.js')

# ══ حِزَمُ التنزيلِ تَتبع البناءَ ولا تَتخلّف ═══════════════════════
# ‎build.py‎ يَكتب ‎data/*.json‎ في مجلّدِ المصدر، وهذا المستودعُ نسخةٌ
# منها تُرفَع مع الحزمة. وكانت تُنسَخ باليدِ مرّةً ثمّ تُنسى — فبقيت
# ههنا نسخةٌ من ٣ ديسمبر بينما نصُّ النواةِ في ‎index.html‎ قد صُحِّح.
# فمَن نزَّل المصحفَ قرأ النصَّ القديمَ ومَن لم يُنزِّلْه قرأ الجديد.
# وما يُنسى يُزال لا يُتذكَّر: يُنسَخ في كلِّ نشرةٍ ويُقابَل حجمُه.
def copy_data():
    src = pathlib.Path(__file__).resolve().parent.parent / 'irtaqi' / 'data'
    if not src.is_dir():
        print('  ⚠ لم أجد data في مجلّدِ المصدر — لم تُحدَّث الحِزَم')
        return
    dst = pathlib.Path('data'); dst.mkdir(exist_ok=True)
    for f in sorted(src.glob('*.json')):
        t = dst / f.name
        old = t.stat().st_size if t.exists() else 0
        if old == f.stat().st_size and t.exists() and t.read_bytes() == f.read_bytes():
            continue
        shutil.copy2(f, t)
        print('  data/%s  %.0f ← %.0f ك.ب' % (f.name, f.stat().st_size / 1024, old / 1024))


if __name__ == '__main__':
    gen_function()
    copy_data()
    raise SystemExit(main())
