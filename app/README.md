# رها ویس | Raha Voice 0.4.0

نسخهٔ آزمایشی برای اندروید ۸ به بالا با Android System WebView به‌روز و ویندوز ۱۰ و ۱۱ نسخهٔ x64 با WebView2 و ‎.NET Framework 4.8. اجرا روی دستگاه واقعی هنوز بررسی نشده است.

## انتخاب مدل فارسی

در صفحهٔ اصلی «مدل فارسی» را باز کنید. مدل اصلی پیش‌فرض است و می‌توانید بین آن، رها ۰.۳ و دو نسخهٔ آزمایشی Lite جابه‌جا شوید. تمام این گزینه‌ها همراه برنامه‌اند. برای افزودن نسخهٔ جدید سازگار با لایهٔ خروجی Lite، فایل fa.tzf.gz یا ZIP حاوی آن را وارد کنید. نسخه‌های محلی با پیشوند شناسهٔ SHA-256 نمایش داده می‌شوند. با انتخاب نسخهٔ دیگر می‌توانید به وضعیت قبلی برگردید.

برای Base و Small از وزن‌های چندزبانهٔ Whisper استفاده می‌شود. هر مدل را یک بار از برنامه دانلود کنید یا فایل اصلی Q5_1 را وارد کنید. در دستگاه‌های کم‌حافظه و برای دیکتهٔ زنده Lite را امتحان کنید. در Whisper زمان تک‌واژه‌ها تخمینی است و گفتار زنده به‌صورت قطعه‌ای تبدیل می‌شود.

در «مقایسهٔ سرعت و دقت» فایل را انتخاب و برای محاسبهٔ نرخ خطای واژه، متن مرجع ۲۰ ثانیهٔ نخست یا کل فایل کوتاه‌تر را وارد کنید. نتیجهٔ یک نمونه نمایندهٔ همهٔ صداها نیست. جزئیات آزمون و محدودیت‌ها در [گزارش](QA-FA.md) آمده است.

## شروع

۱. برای دیکتهٔ فارسی، «فارسی» و «سریع» را انتخاب کنید. در فایل‌های ضبط‌شده «دقیق» را امتحان کنید. در حالت «متعادل» و «دقیق» موتور TinyASR و نسخه‌های Lite از نام‌های پیشنهادی استفاده می‌کنند. در یک نشست، یک زبان اصلی انتخاب می‌شود. برای گفتار ترکیبی فارسی و انگلیسی، فارسی را دستی انتخاب کنید.

۲. محیط صدا را با توجه به منبع انتخاب کنید. حالت پیش‌فرض «بدون فیلتر» است. کاهش صدای بم و تنظیم سطح صدا با فیلترهای محلی انجام می‌شود. در ضبط زنده حذف پژواک و کاهش نویز به قابلیت WebView و سخت‌افزار بستگی دارد. فاصله‌های سکوت از زمان زیرنویس حذف نمی‌شوند.

۳. از «شروع ضبط» یا «فایل صوتی یا ویدئو» استفاده کنید. پشتیبانی کدک به دستگاه بستگی دارد. ضبط با خروج از برنامه تمام می‌شود. برای تبدیل طولانی برنامه را باز نگه دارید. در صورت خطای فرمت، WAV تک‌کانالهٔ ۱۶ کیلوهرتز را امتحان کنید.

۴. «بازبینی» متن اولیه و واژه‌های قابل پخش را نشان می‌دهد. کشیدگی، مکث و اختلاف دو خوانش با رنگ نارنجی مشخص می‌شوند. این رنگ به‌معنای خطای قطعی نیست. در حالت دقیق تا ۶۰ ثانیهٔ گفتار فارسی، خوانش دوم روی کل کلیپ کوتاه اجرا می‌شود. در فایل‌های بلند روی واژه بزنید و از بازشناسی دستی همان بخش استفاده کنید. بازشناسی جایگزین را پیش از اعمال دستی بررسی کنید.

۵. «یادگیری اصلاح» را پس از ویرایش متن بزنید. هر دو عبارت را بررسی و تأیید کنید. واژه‌نامهٔ شخصی محلی است و با افزودن یک کلمه، وزن‌های اصلی مدل تغییر نمی‌کند. در تنظیمات می‌توانید تا ۳۲ نام یا عبارت کم‌کاربرد وارد کنید. عبارت‌ها هنگام تشخیص در حالت متعادل و دقیق اولویت می‌گیرند. جایگزینی تأییدشدهٔ کاربر جداگانه به کلمات کامل اعمال می‌شود.

۶. سبک «عین گفتار» خروجی اولیه را نشان می‌دهد. «ویرایش پایه» نگارش فارسی را اصلاح می‌کند. سبک‌های محاوره‌ای، رسمی و اداری تبدیل‌های قاعده‌محور دارند. سبک زیرنویس قطعات کوتاه‌تری می‌سازد. با تغییر سبک، برنامه قبل از جایگزینی اصلاحات دستی سؤال می‌کند.

۷. تبدیل عددهای گفتاری و فرمان‌های نگارشی از تنظیمات فعال می‌شوند و در ابتدا خاموش‌اند. نمونه‌ها شامل «ساعت هشت و نیم»، «بیست و پنج درصد»، «هفتم دی»، «نقطه»، «ویرگول»، «خط بعد» و «پاراگراف جدید» است. شماره، مبلغ، تاریخ و نشانی ایمیل را با صدا تطبیق دهید. تبدیل گفتاری نشانی به ساختارهای مشخص با نام لاتین محدود است.

۸. در «زیرنویس» متن هر قطعه را ویرایش کنید. TXT متن اصلی، SRT و VTT زیرنویس و JSON هر دو را همراه با واژه‌ها و زمان‌بندی نگه می‌دارند. ویرایش متن اصلی خودبه‌خود تغییرات را به زیرنویس منتقل نمی‌کند.

## دیکته در برنامه‌های دیگر

- اندروید را از تنظیمات رها ویس به صفحهٔ فعال‌سازی صفحه‌کلید ببرید. در کادر مقصد رها ویس را انتخاب و بعد از پایان گفتار «درج متن» را بزنید. ورود در فیلد رمز استاندارد مسدود است.
- روی ویندوز رها ویس را باز نگه دارید و در برنامهٔ مقصد Ctrl + Alt + Space را بزنید. با همین میان‌بر پایان دهید. تأیید درج، کلیپ‌بورد را تغییر می‌دهد و متن را به پنجرهٔ قبلی می‌فرستد. سطح دسترسی پنجره‌ها می‌تواند مانع درج شود.

## حریم خصوصی

تشخیص روی دستگاه است. دانلود بسته‌های زبان به GitHub و دریافت دو مدل اختیاری Whisper به Hugging Face متصل می‌شود. فارسی، انگلیسی، روسی و اوکراینی همراه برنامه هستند. ذخیرهٔ سوابق در ابتدا خاموش است. سوابق شامل متن و زمان‌بندی است و رمزگذاری جداگانه ندارد. برای بازشنوی، صدای ضبط زنده تا سقف ۲۰ دقیقه فقط در حافظه نگه داشته می‌شود. در ضبط طولانی‌تر بازشنوی ضبط زنده غیرفعال می‌شود. صوت در سوابق ذخیره نمی‌شود. برای صفحه‌کلید، ذخیرهٔ تاریخچه و بازشنوی ضبط غیرفعال است.

## Build and source

Raha Voice is distributed under GPL-3.0-or-later. No warranty. The signing key and passwords are intentionally excluded from the public source. Keep them private. Future Android builds must keep com.raha.voice, increment versionCode from 9 and use the same signer. Certificate SHA-256 is f22b29c56a0bbe1899a9d51690772c94c2164281d7b39f438eb05eac04f0c518.

The app uses a shared local HTML interface and a single-threaded TinyASR WebAssembly worker with SIMD. It does not start a web server. Android uses Java and a WebView client. Windows uses a C# WinForms host and WebView2. The portable EXE unpacks its files into a unique temporary directory, launches the app and attempts cleanup on exit. Its browser profile remains in LocalAppData/RahaVoice/Profile. The EXE is not Authenticode signed.

From this directory under Linux with Bash, OpenJDK 21, Android SDK 35 build tools, zip, curl, unzip, SHA-256 utilities and Mono mcs with WinForms installed, run the following. Set absolute paths for the keystore and its password file. Supply WVZIP for offline builds with an existing Microsoft.Web.WebView2 1.0.2903.40 NuGet package.

```bash
export ANDROID_JAR="$ANDROID_HOME/platforms/android-35/android.jar"
export TOOLS="$ANDROID_HOME/build-tools/35.0.0"
export KEYSTORE="/private/RahaVoice.p12"
export PASSFILE="/private/password.txt"
bash build-android.sh
bash build-windows.sh
mcs -out:/tmp/Verify.exe tests/Verify.cs
mono /tmp/Verify.exe dist/RahaVoice-0.4.0-win-x64.exe
# Python playground requires Playwright, Chromium, ffmpeg and espeak-ng
CHROMIUM=/usr/bin/chromium python3 tests/check.py
```

### Dependencies

- [TinyASR](https://github.com/dkaraush/tinyasr/tree/39021c5372df3d311c9968583c60331e03ab097b) at 39021c5372df3d311c9968583c60331e03ab097b. See upstream/ for Rust and WebAssembly source and build instructions, ui/data for unchanged shipped models and single-threaded WebAssembly. Optional packs use upstream Git object IDs and sizes from that revision. GPL-3.0-or-later. Model training data attribution is in upstream/README.md. Silero VAD uses the MIT license in ui/Silero-LICENSE.txt.
- [Vazirmatn 33.003](https://github.com/rastikerdar/vazirmatn) under SIL OFL. See ui/OFL.txt.
- [Mediabunny 1.66.8](https://www.npmjs.com/package/mediabunny/v/1.66.8) under MPL 2.0. Unchanged browser bundle in ui/media.js and corresponding sources under vendor/mediabunny.
- Microsoft WebView2 SDK 1.0.2903.40. See windows/WebView2-LICENSE.txt. The system WebView2 runtime is not included.


- [whisper.cpp v1.5.5](https://github.com/ggml-org/whisper.cpp/tree/v1.5.5), MIT. C/C++ sources are in whisper/src. Build the embedded browser module using Emscripten 3.1.69 with bash whisper/build.sh. The app loads the module only for the optional Whisper engines.
- [Multilingual Whisper GGML models](https://huggingface.co/ggerganov/whisper.cpp/tree/main) are separate optional downloads. The manager accepts ggml-base-q5_1.bin and ggml-small-q5_1.bin with the exact sizes and SHA-256 hashes recorded in ui/models.js. Audio and transcripts never accompany these requests. Only compatible TinyASR output-head revisions are supported for custom Lite imports.
- The bundled binary deltas were exported from the privately stored step-00000850.pt using research/export_lite.py, Python 3 and NumPy. The checkpoint SHA-256 is 7f807cdb8e39a3725f4a2a849947ada01a0e1cbf11626e83fdc88ba82353ff3f. No checkpoint is required to build or run the app. The training run updated the joiner output layer. The 800 and 850 suffixes identify the saved steps.
- Run python3 tests/verify_release.py after the Android and Windows builds to verify the signing identity and packaged resources. To reproduce the speech trial, put the FLEURS fa_ir test.tsv and test/ folder together and run python3 tests/speech.py /path/to/fa_ir with CHROMIUM configured. The hour timeline test accepts a short WAV as its only argument. See tests/models.py and tests/manager.py for local package tests.
