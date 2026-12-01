import os
import re
import threading

from kivy.app import App
from kivy.clock import Clock
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.progressbar import ProgressBar
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.utils import platform

# ---------- أندرويد ----------
if platform == "android":
    from android.runnable import run_on_ui_thread
    from jnius import autoclass

    PythonActivity = autoclass("org.kivy.android.PythonActivity")
    activity = PythonActivity.mActivity
    WebView = autoclass("android.webkit.WebView")
    WebViewClient = autoclass("android.webkit.WebViewClient")
    LayoutParams = autoclass("android.view.ViewGroup$LayoutParams")
    FLP = autoclass("android.widget.FrameLayout$LayoutParams")
else:
    def run_on_ui_thread(f):
        return f
    activity = None

# ---------- شهادات SSL ----------
try:
    import certifi
    os.environ["SSL_CERT_FILE"] = certifi.where()
except Exception:
    pass

# ---------- العربي ----------
try:
    import arabic_reshaper
except Exception:
    arabic_reshaper = None

_ar = re.compile(r"[\u0600-\u06FF]")
_lat = re.compile(r"[A-Za-z0-9]")


def T(s):
    """يوصّل الحروف العربي ويعكس النص لو كله عربي (بدون إنجليزي/أرقام)."""
    if not arabic_reshaper or not _ar.search(s):
        return s
    r = arabic_reshaper.reshape(s)
    return r if _lat.search(s) else r[::-1]


FONT = "Roboto"
for p in (
    "/system/fonts/NotoNaskhArabic-Regular.ttf",
    "/system/fonts/NotoSansArabic-Regular.ttf",
    "/system/fonts/DroidSansArabic.ttf",
):
    if os.path.exists(p):
        LabelBase.register(name="AR", fn_regular=p)
        FONT = "AR"
        break

BG = (0.07, 0.07, 0.10, 1)
RED = (0.9, 0.2, 0.2, 1)
GRAY = (0.18, 0.18, 0.24, 1)
BAR_H = dp(172)


def app_dir():
    try:
        return activity.getExternalFilesDir(None).getAbsolutePath()
    except Exception:
        return os.getcwd()


def publish_to_downloads(path):
    """ينسخ الملف لمجلد Download/Hamo عبر MediaStore (أندرويد 10+)."""
    try:
        ContentValues = autoclass("android.content.ContentValues")
        Downloads = autoclass("android.provider.MediaStore$Downloads")
        FileInputStream = autoclass("java.io.FileInputStream")
        FileUtils = autoclass("android.os.FileUtils")
        ext = path.rsplit(".", 1)[-1].lower()
        mime = {"mp4": "video/mp4", "m4a": "audio/mp4", "webm": "video/webm",
                "mp3": "audio/mpeg"}.get(ext, "application/octet-stream")
        values = ContentValues()
        values.put("_display_name", os.path.basename(path))
        values.put("mime_type", mime)
        values.put("relative_path", "Download/Hamo")
        resolver = activity.getContentResolver()
        uri = resolver.insert(Downloads.EXTERNAL_CONTENT_URI, values)
        out = resolver.openOutputStream(uri)
        FileUtils.copy(FileInputStream(path), out)
        out.close()
        os.remove(path)
        return True
    except Exception:
        return False


class HamoApp(App):
    cur_url = ""
    wv = None

    # ---------- الواجهة ----------
    def build(self):
        Window.clearcolor = BG
        Window.bind(on_keyboard=self.on_key)
        root = BoxLayout(orientation="vertical")
        root.add_widget(Widget())  # مكان الـ WebView

        bar = BoxLayout(orientation="vertical", size_hint_y=None,
                        height=BAR_H, padding=dp(6), spacing=dp(5))

        r1 = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(5))
        self.inp = TextInput(
            hint_text=T("اكتب رابط أو كلمة بحث"), font_name=FONT,
            multiline=False, write_tab=False, padding=[dp(10), dp(12)])
        self.inp.bind(on_text_validate=self.go)
        go = Button(text="→", size_hint_x=None, width=dp(56),
                    background_normal="", background_color=GRAY)
        go.bind(on_release=self.go)
        r1.add_widget(self.inp)
        r1.add_widget(go)
        bar.add_widget(r1)

        r2 = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(5))
        back = Button(text="◀", size_hint_x=None, width=dp(56),
                      background_normal="", background_color=GRAY)
        back.bind(on_release=lambda *_: self.go_back())
        self.dl = Button(text=T("⬇  تحميل"), font_name=FONT, font_size="18sp",
                         background_normal="", background_color=RED)
        self.dl.bind(on_release=self.on_download)
        r2.add_widget(back)
        r2.add_widget(self.dl)
        bar.add_widget(r2)

        self.bar_pb = ProgressBar(max=100, value=0, size_hint_y=None,
                                  height=dp(8))
        bar.add_widget(self.bar_pb)
        self.status = Label(text=T("افتح فيديو واضغط تحميل"), font_name=FONT,
                            font_size="13sp", halign="center", valign="middle")
        self.status.bind(size=lambda w, s: setattr(w, "text_size", s))
        bar.add_widget(self.status)
        root.add_widget(bar)

        Clock.schedule_once(lambda dt: self.make_webview(), 0.6)
        Clock.schedule_interval(self.poll, 1.5)
        return root

    def set_status(self, text, pct=None):
        def _u(dt):
            self.status.text = T(text)
            if pct is not None:
                self.bar_pb.value = pct
        Clock.schedule_once(_u)

    # ---------- WebView ----------
    @run_on_ui_thread
    def make_webview(self):
        if platform != "android":
            return
        h = int(Window.height - BAR_H)
        self.wv = WebView(activity)
        s = self.wv.getSettings()
        s.setJavaScriptEnabled(True)
        s.setDomStorageEnabled(True)
        s.setMediaPlaybackRequiresUserGesture(False)
        self.wv.setWebViewClient(WebViewClient())
        activity.addContentView(self.wv, FLP(-1, h, 48))
        self.wv.loadUrl("https://m.youtube.com")

    @run_on_ui_thread
    def load(self, url):
        if self.wv:
            self.wv.loadUrl(url)

    @run_on_ui_thread
    def go_back(self):
        if self.wv and self.wv.canGoBack():
            self.wv.goBack()

    @run_on_ui_thread
    def read_url(self):
        try:
            self.cur_url = str(self.wv.getUrl() or "")
        except Exception:
            pass

    def poll(self, dt):
        self.read_url()
        if self.cur_url and not self.inp.focus:
            self.inp.text = self.cur_url

    def on_key(self, window, key, *args):
        if key == 27:  # زرار الرجوع
            self.go_back()
            return True
        return False

    def go(self, *_):
        t = self.inp.text.strip()
        if t == "233566":
            self.inp.text = ""
            self.inp.focus = False
            self.load("https://www.google.com")
            return
        if not t:
            return
        if not t.startswith("http"):
            if " " in t or "." not in t:
                t = "https://www.google.com/search?q=" + t.replace(" ", "+")
            else:
                t = "https://" + t
        self.inp.focus = False
        self.load(t)

    # ---------- التحميل ----------
    def on_download(self, *_):
        self.read_url()
        Clock.schedule_once(self.probe_start, 0.4)

    def probe_start(self, dt):
        url = self.cur_url
        if not url.startswith("http"):
            self.set_status("افتح صفحة فيديو الأول", 0)
            return
        self.dl.disabled = True
        self.set_status("بحلل الرابط...", 0)
        threading.Thread(target=self.probe, args=(url,), daemon=True).start()

    def probe(self, url):
        try:
            import yt_dlp
            with yt_dlp.YoutubeDL({"quiet": True, "noplaylist": True}) as ydl:
                info = ydl.extract_info(url, download=False)
            if "entries" in info:
                info = info["entries"][0]
            by_h = {}
            for f in info.get("formats", []):
                if (f.get("vcodec") not in (None, "none")
                        and f.get("acodec") not in (None, "none")
                        and f.get("height")):
                    size = f.get("filesize") or f.get("filesize_approx") or 0
                    mb = f" - {size / 1048576:.0f}MB" if size else ""
                    by_h[f["height"]] = (
                        f"🎬 {f['height']}p {f.get('ext', '')}{mb}",
                        f["format_id"])
            options = [by_h[h] for h in sorted(by_h, reverse=True)]
            if not options:
                options.append(("🎬 best", "best"))
            options.append(("🎵 audio m4a", "bestaudio[ext=m4a]/bestaudio"))
            Clock.schedule_once(
                lambda dt: self.show_options(url, info.get("title", ""), options))
            self.set_status("اختار الجودة", 0)
        except Exception as e:
            self.set_status(f"مقدرتش أحلل الرابط 😕 {str(e)[:90]}", 0)
        finally:
            Clock.schedule_once(lambda dt: setattr(self.dl, "disabled", False))

    def show_options(self, url, title, options):
        box = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(6))
        grid = GridLayout(cols=1, spacing=dp(6), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        pop = Popup(title=T(title)[:60], title_font=FONT,
                    content=box, size_hint=(0.92, 0.6))
        for label, fmt in options:
            b = Button(text=T(label), font_name=FONT, size_hint_y=None,
                       height=dp(52), background_normal="",
                       background_color=GRAY)
            b.bind(on_release=lambda w, f=fmt: (pop.dismiss(),
                                                self.download(url, f)))
            grid.add_widget(b)
        sv = ScrollView()
        sv.add_widget(grid)
        box.add_widget(sv)
        pop.open()

    def download(self, url, fmt):
        self.dl.disabled = True
        self.set_status("بحمل...", 0)
        threading.Thread(target=self.work, args=(url, fmt), daemon=True).start()

    def hook(self, d):
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            if total:
                pct = d.get("downloaded_bytes", 0) * 100 / total
                self.set_status(f"بحمل... {pct:.0f}%", pct)

    def work(self, url, fmt):
        try:
            import yt_dlp
            opts = {
                "format": fmt,
                "outtmpl": os.path.join(app_dir(), "%(title).80s.%(ext)s"),
                "noplaylist": True,
                "quiet": True,
                "progress_hooks": [self.hook],
            }
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
                path = ydl.prepare_filename(info)
            if publish_to_downloads(path):
                self.set_status("تمام ✅ اتحفظ في Download/Hamo", 100)
            else:
                self.set_status(f"تمام ✅ اتحفظ في:\n{path}", 100)
        except Exception as e:
            self.set_status(f"حصل خطأ 😕 {str(e)[:100]}", 0)
        finally:
            Clock.schedule_once(lambda dt: setattr(self.dl, "disabled", False))


if __name__ == "__main__":
    HamoApp().run()
