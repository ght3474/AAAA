# راهنمای اجرای آزمایشی

این راهنما استقرار امن سازمانی نیست. پشتیبان، TLS، Rate limiting، RBAC، PostgreSQL و Windows باید پیش از استقرار واقعی تکمیل و آزمایش شوند. به `README.md` برای مراحل محیط Python 3.11، تنظیم `NOVIN_SECRET`، `alembic upgrade head`، bootstrap و اجرای API رجوع کنید. روی دیتابیس قدیمی پیش از migration از backup و تطبیق schema اطمینان حاصل کنید؛ downgrade برخی migrationها مخرب است.

برای دسکتاپ علاوه بر وابستگی‌های قبلی `pip install -r requirements-desktop.txt` و سپس `python desktop/main.py` را روی سیستم دارای محیط گرافیکی اجرا کنید. PySide6 در Linux آزمایشی نصب شد اما Qt به علت نبود `libGL.so.1` قابل اجرا نبود؛ اجرای Windows، نصب‌کننده و نسخه تمیز ویندوز آزمون نشده و ارائه نشده‌اند. فایل lock قبلی همه وابستگی‌های Desktop و تمام سیستم‌عامل‌ها را پوشش نمی‌دهد.
