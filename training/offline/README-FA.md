# تبدیل آفلاین رها

بسته را استخراج کنید. فایل صوتی روی همان دستگاه پردازش می‌شود. خروجی‌ها کنار فایل ورودی با پسوندهای txt و srt و vtt و json قرار می‌گیرند. در JSON زمان اجرا، ضریب سرعت و زمان کلمه‌ها نیز ذخیره می‌شود.

## Lite

در ویندوز ۶۴ بیتی بستهٔ آمادهٔ Raha-Lite را استخراج و پس از پشتیبان‌گیری، دو فایل داخل models را با فایل‌های هم‌نام مدل آموزش‌دیده عوض کنید. فایل صوتی را روی Transcribe.cmd بکشید. برای WAV تک‌کانالهٔ PCM16 با نرخ ۱۶ کیلوهرتز نیازی به نصب نیست. برای فرمت‌های رایج ویندوز، بستهٔ آماده از Media Foundation استفاده می‌کند. اگر فرمت پشتیبانی نشد FFmpeg را در PATH یا فایل ffmpeg.exe را کنار offline.py قرار دهید.

برای ساخت کتابخانه در لینوکس با Rust 1.90 یا جدیدتر و پایتون ۳٫۱۱ به بالا در پوشهٔ استخراج‌شده اجرا کنید.

    rustc --edition=2024 --crate-type=cdylib --crate-name=tinyasr --cfg 'feature="std"' --cfg 'feature="c-api"' -C target-cpu=native -C opt-level=3 -C panic=abort -o libtinyasr.so native/src/lib.rs
    python offline.py voice.wav --threads 2 --beam 1

## Whisper Base و Small

در سیستمی با پایتون ۳٫۱۱ یا ۳٫۱۲ یک بار وابستگی‌ها را آماده کنید. بعد از نصب، مدل را با مسیر محلی اجرا کنید.

    python -m pip install -r requirements.txt
    python offline.py "recording.m4a" --whisper models --threads 4 --beam 1

برای انتقال به رایانه‌ای بدون شبکه، روی رایانه‌ای با سیستم‌عامل، معماری و پایتون یکسان فرمان اول را اجرا و پوشهٔ wheels را منتقل کنید. فرمان دوم روی مقصد اجرا می‌شود.

    python -m pip download --only-binary=:all: -r requirements.txt -d wheels
    python -m pip install --no-index --find-links wheels -r requirements.txt

گزینهٔ --batch 4 برای آزمون سرعت در حافظهٔ کافی است. گزینهٔ --cuda به GPU سازگار و CUDA و cuDNN متناسب نیاز دارد. مسیر پیش‌فرض CPU و INT8 است. روش دسته‌ای می‌تواند مرزبندی جمله‌ها را تغییر دهد. برای مقایسهٔ کیفیت از --beam 4 هم استفاده کنید. در هر بار اجرا فایل‌های خروجی هم‌نام جایگزین می‌شوند. برای جدا کردن نتایج از --out result/run2 استفاده کنید.
