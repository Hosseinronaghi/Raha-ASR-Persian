# Raha ASR Persian | رها ویس

رها ویس گفتار فارسی را روی دستگاه به متن تبدیل می‌کند. این مخزن شامل برنامهٔ اندروید و ویندوز، کد آموزش سه مدل، دفترچه‌های کولب و آزمون‌های دقت است.

## دریافت نسخهٔ ۰.۴.۰

[اندروید APK](https://github.com/Hosseinronaghi/Raha-ASR-Persian/releases/download/v0.4.0/RahaVoice-0.4.0.apk) · [ویندوز x64](https://github.com/Hosseinronaghi/Raha-ASR-Persian/releases/download/v0.4.0/RahaVoice-0.4.0-win-x64.exe) · [انتشار و هش‌ها](https://github.com/Hosseinronaghi/Raha-ASR-Persian/releases/tag/v0.4.0)

- اندروید ۸ به بالا با WebView به‌روز، شناسهٔ com.raha.voice و همان امضای نسخهٔ ۰.۳.۰
- ویندوز ۱۰ یا ۱۱ با WebView2 و NET Framework 4.8، قابل حمل و فاقد امضای Authenticode
- [راهنمای کار با برنامه](app/README.md) و [گزارش آزمون نسخه](app/QA-FA.md). نصب روی دستگاه واقعی هنوز بررسی نشده است.

## انتخاب مدل

در «مدل فارسی»، TinyASR یا یکی از دو ذخیرهٔ آزمایشی Raha Lite را انتخاب کنید. مدل‌ها همراه برنامه‌اند. برای Base و Small، وزن‌های اصلی چندزبانهٔ Whisper به‌صورت اختیاری دریافت می‌شوند. پس از نصب، برای تبدیل صدا به اینترنت نیازی نیست. ورودی سفارشی Lite می‌تواند یک فایل fa.tzf.gz یا ZIP خروجی آموزش باشد. زمان واژه‌ها در Whisper تقریبی است. برای فایل‌های بلند از TinyASR یا Lite شروع کنید.

| بخش | محتوا |
|---|---|
| [app](app) | سورس کامل، مدل‌ها، WebAssembly، ساخت و آزمون بسته‌ها |
| [training](training) | کد آموزش لایهٔ خروجی Lite، آموزش LoRA برای Base و Small، خروجی آفلاین |
| [notebooks](notebooks) | دفترچهٔ اصلی و ادامه از Drive |
| [evaluation](evaluation) | آزمون تکرارپذیر مدل‌های فارسی روی دو مجموعه |
| [release](release) | بازیابی آفلاین فایل‌های اصلی APK و EXE بدون نیاز به کلید خصوصی |

## آموزش با کولب

۱. [آزمون GPU هر سه مدل و آغاز آموزش Lite](https://colab.research.google.com/github/Hosseinronaghi/Raha-ASR-Persian/blob/main/notebooks/Raha-GPU-Test-and-Lite.ipynb) را باز کنید. یک GPU رایگان در دسترس انتخاب کنید، کد را مرور کنید و Run all را بزنید. اتصال Drive به کد دفترچه اجازهٔ دسترسی به فایل‌های Drive می‌دهد. خروجی در MyDrive/Raha-ASR-Persian نوشته می‌شود.

۲. برای اجرای مستقل نام اجرای تازه بگذارید. برای ادامهٔ همان آموزش، نام قبلی را ثابت نگه دارید. پس از دانلود داده‌ها، عدد resume باید با ذخیرهٔ مورد انتظار برابر باشد. تأیید آزمون‌های کوتاه فقط سلامت فنی مسیر را نشان می‌دهد.

۳. [دفترچهٔ ادامهٔ اختصاصی Lite](https://colab.research.google.com/github/Hosseinronaghi/Raha-ASR-Persian/blob/main/notebooks/Raha-Lite-Resume.ipynb) برای مالک اجرای اولیه است. وجود ذخیرهٔ سازگار گام ۸۵۰ یا بالاتر و گزارش سه آزمون در Drive لازم است. این دفترچه برای آموزش از صفر مناسب نیست. فایل‌های وضعیت آموزش و کلید امضا در این مخزن عمومی نیستند.

۴. گام‌های ۸۰۰ و ۸۵۰ فقط نسخه‌های میانی‌اند. مدل Lite در این برنامه فقط لایهٔ خروجی را تنظیم می‌کند. نتیجهٔ نهایی پس از آموزش و ارزیابی جداگانه مشخص می‌شود. فایل Raha-lite-offline.zip پس از پایان آموزش در مسیر full/lite قابل دریافت است.

## نتیجهٔ آزمون فارسی

نرخ خطای واژه روی ۵۸۰ فایل، با روش یکسان‌سازی اپ به دست آمد. عدد کمتر بهتر است. این جدول مربوط به مدل‌های همراه برنامه است.

| مجموعه | تعداد | مدل اصلی | لایت ۸۰۰ | لایت ۸۵۰ |
|---|---:|---:|---:|---:|
| فلورس | ۳۲۴ | ۷٫۶۳٪ | ۸٫۰۷٪ | ۷٫۹۶٪ |
| نیشکر | ۲۵۶ | ۶٫۶۰٪ | ۵٫۷۱٪ | ۵٫۶۲٪ |

[گزارش فارسی](evaluation/Raha-Lite-850-Evaluation-FA.md) · [اعداد کامل](evaluation/metrics.json) · [روش بازتولید](evaluation/README.md)

## License

GPL-3.0-or-later. See [training notices](training/NOTICE.md), [app dependencies](app/README.md#dependencies) and the included third-party licenses. Voice recordings, private checkpoints and credentials are excluded.
