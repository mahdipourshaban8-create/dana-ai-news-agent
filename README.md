# DANA AI News Agent

یک ایجنت سبک و محلی با Python برای جمع‌آوری اخبار هوش مصنوعی از فیدهای RSS، ذخیره بدون تکرار در SQLite، ترجمه و خلاصه‌سازی فارسی با مدل محلی (LM Studio / Bionic) و انتشار خودکار در تلگرام.

## جریان کار پروژه

```text
RSS Feeds -> SQLite (Deduplication) -> Local LLM (Port 1235) -> Telegram -> Windows Task Scheduler
```

## امکانات فعلی
- دریافت اخبار از فیدهای RSS (`TechCrunch AI`، `Hugging Face Blog` و `MIT Tech Review AI`)
- جلوگیری از ثبت و ارسال اخبار تکراری با هش URL در `data/news_agent.db`
- ترجمه و خلاصه‌سازی فارسی از طریق سرور محلی سازگار با OpenAI API (`qwen2.5-vl-3b-instruct`)
- قالب‌بندی امن HTML برای پیام‌های تلگرام
- پشتیبانی از حالت پیش‌نمایش (`DRY_RUN=true`) و ثبت لاگ اجرا در `logs/task_run.log`

## پیش‌نیازها
- Python 3
- برنامه **LM Studio / Bionic** با سرور محلی فعال (پورت پیش‌فرض `1235`)
- یک ربات تلگرام (ساخته‌شده با `@BotFather`) که در کانال یا گروه مقصد ادمین باشد
- سیستم با حدود ۸ گیگابایت رم برای اجرای مدل `qwen2.5-vl-3b-instruct`

## نصب و اجرا

1. ساخت و فعال‌سازی محیط مجازی و نصب کتابخانه‌ها:
```cmd
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
```

2. کپی فایل تنظیمات نمونه و وارد کردن مقادیر خودت:
```cmd
copy .env.example .env
notepad .env
```

3. تست اولیه (پیشنهاد می‌شود برای تست اول مقدار `DRY_RUN=true` بماند):
```cmd
python main.py
```

4. زمان‌بندی ساعتی در ویندوز (اختیاری):
- فایل `run_agent.example.bat` را با نام `run_agent.bat` کپی کن و مسیرش را در **Windows Task Scheduler** روی تکرار `1 hour` تنظیم کن.

## محدودیت‌های نسخه محلی
- اگر سیستم خاموش باشد، به حالت `Sleep` برود یا سرور LM Studio / Bionic بسته باشد، ترجمه و انتشار متوقف می‌شود (و خبرهای جدید تا روشن شدن دوباره به‌صورت `pending` در دیتابیس می‌مانند).
- کیفیت ترجمه فارسی در مدل‌های کوچک ۳ میلیاردی تصویری-متنی (VL) محدودیت دارد و ممکن است گاهی بخشی از جزئیات فنی را خلاصه یا جابه‌جا کند.
