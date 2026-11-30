# گزارش آزمون — 2026-11-30

Python 3.11/Linux؛ دستور `NOVIN_TEST_REDIS_URL=redis://127.0.0.1:6387/15 .venv/clean/bin/python -m pytest -q`: ۲۵ موفق، ۱ skip و ۱ هشدار deprecation. تست GUI به علت نبود libGL اجرا نشد. `pip check` موفق. Redis 7.2.7 در محیط آزمایشی محلی ساخته و اجرا شد؛ تست شامل استفاده چندفرآیندی، درخواست‌های ورود و خطای قطع Redis بود. فایل SQLite و سرویس Redis آزمایشی داده عملیاتی نیستند.

PostgreSQL، Windows، نصب‌کننده، backup/restore، تست نفوذ و بار ۱۰ کاربر انجام نشده‌اند. نتایج تست به‌معنی پذیرش امنیت یا کامل بودن محصول نیست. در نبود `NOVIN_TEST_REDIS_URL` تست‌های یکپارچه Redis skip می‌شوند.
