# PROJECT STATUS — NOVIN INTELLIGENCE

## وضعیت پایه پیش از تغییر (2026-11-30)
مخزن شامل API تک‌فایلی، bootstrap با create_all، کلاینت ورود PySide6، تست API با SQLite، مستندات و ZIP قدیمی بود. `pip check`: موفق؛ pytest: یک تست موفق و یک هشدار deprecation در Starlette/AnyIO. PostgreSQL، Docker و محیط گرافیکی Windows در این محیط در دسترس نبودند. تست فوق کارکرد PostgreSQL یا ۱۰ کاربر را اثبات نمی‌کند.

ریسک‌های شناسایی‌شده: عدم وجود migration، refresh/revocation، rate limit، audit، RBAC دانه‌ریز و مدیریت جلسه؛ bootstrap هم‌زمان ایمن نیست؛ پاسخ ورود برای کاربر ناموجود سریع‌تر از رمز اشتباه است؛ URL کلاینت با prefix بررسی می‌شود و ممکن است نام میزبان جعلی را قبول کند؛ توکن تنها تا انقضا معتبر است؛ API نسخه‌بندی و pagination ندارد. ZIP قبلی فقط snapshot تاریخی است.

## فازها
| فاز | وضعیت | شرح |
|---|---|---|
| ۰ — بررسی و اصلاح | In Progress | بررسی اولیه، migration پایه و اصلاحات محدود انجام شد؛ چرخش و لغو اولیه نشست افزوده شد؛ مدیریت کامل session و آزمون PostgreSQL باقی است. |
| ۱ — زیرساخت | Not Started | Redis/Celery، RBAC کامل، audit، shell و API client باقی است. |
| ۲ — بانک اطلاعاتی | Not Started | موجودیت‌های کسب‌وکار و provenance باقی است. |
| ۳ — Crawl | Not Started | نیازمند طراحی امنیتی، صف پایدار و پایلوت مجاز. |
| ۴ — Document Intelligence | Not Started | PDF/OCR/AI و شواهد باقی است. |
| ۵ — مقایسه | Not Started | مقایسه، scoring و گزارش باقی است. |
| ۶ — بازار | Blocked | اتصال منابع نیازمند بررسی مجوز و دسترسی واقعی است؛ پیاده‌سازی شروع نشده. |
| ۷ — کشف بازار | Not Started | دیوار دستی، نشان مجاز و سرنخ‌ها باقی است. |
| ۸ — مدیریت | Not Started | وظایف، یادآوری، گزارش و داشبورد باقی است. |
| ۹ — استقرار | Not Started | نصب، به‌روزرسانی، backup/restore و تست بار باقی است. |

### فاز صفر — معیار پذیرش
- Scope: حفظ داده‌ها و کد موجود، مهاجرت کنترل‌شده، تفکیک تدریجی و بهبود امنیت ورود.
- Files Changed: `backend/app/` به لایه‌های database، model، security و API تفکیک شد؛ bootstrap، کلاینت و مستندات اصلاح شدند؛ Alembic و تست‌های آن افزوده شدند.
- Database Changes: revision پایه users، بدون تغییر مدل داده موجود؛ نیازمند stamp دستی پس از بررسی schema بانک قدیمی. bootstrap دیگر create_all اجرا نمی‌کند.
- API Changes: مسیرهای `/api/v1/` اضافه شدند و مسیرهای قبلی سازگار باقی مانده‌اند. تأخیر بررسی کاربر ناموجود به رمز اشتباه نزدیک‌تر شده است؛ این راهکار rate limiting نیست.
- Tests: ۵ تست موفق شامل API، غیرفعال‌سازی کاربر، URL کلاینت، migration جدید و حفظ رکورد قدیمی در SQLite. `pip check` موفق. یک هشدار deprecation وابستگی وجود دارد. UI، PostgreSQL و Windows آزمایش نشدند.
- Known Issues: فاز صفر تا تکمیل session، بررسی امنیتی و تست یکپارچه PostgreSQL پذیرفته نیست.
- Acceptance Results: Not Accepted.

## ادامه فاز صفر — 2026-11-30
- Scope: افزودن نشست‌های جداگانه، refresh rotation و خروج قابل ابطال؛ فاز صفر همچنان In Progress است.
- Files Changed: `backend/app/models.py`, `backend/app/core/security.py`, `backend/app/api/routes.py`, `migrations/versions/0002_auth_sessions.py`, تست‌ها و مستندات.
- Database Changes: جدول auth_sessions؛ refresh token خام ذخیره نمی‌شود و از هش SHA-256 استفاده می‌شود.
- API Changes: login علاوه بر access token یک refresh token می‌دهد؛ refresh و logout اضافه شدند. توکن‌های نسخه قبل به علت نداشتن session ID دیگر معتبر نیستند.
- Tests: ۶ تست SQLite شامل چرخش، رد refresh قدیمی، logout، قطع access و استقلال نشست‌ها؛ تست رقابت واقعی و PostgreSQL انجام نشده است.
- Known Issues: rate limiting، تشخیص بازپخش و ابطال خانواده نشست، بازیابی رمز، مدیریت دستگاه، ذخیره امن و lifecycle نشست در کلاینت، audit و RBAC دانه‌ریز وجود ندارند. نشست‌های منقضی هنوز پاک‌سازی خودکار ندارند.
- Acceptance Results: Not Accepted؛ محصول نهایی و آماده استقرار نیست.
