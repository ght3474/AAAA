# PROJECT STATUS — NOVIN INTELLIGENCE

بخش‌های قبلی گزارش تاریخی هستند؛ وضعیت جاری در آخرین بخش ثبت شده است.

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

## بررسی جدید و ادامه فاز صفر — 2026-11-30
- فهرست، شدت و برنامه اصلاح: `docs/PHASE_ZERO_REVIEW.md`.
- **Implemented and Tested (فقط SQLite):** تاریخچه هش refreshهای مصرف‌شده، ابطال خانواده نشست پس از replay، نمایش و ابطال نشست‌های متعلق به کاربر، حفظ نشست قبلی در migration؛ تست هم‌زمان دو refresh روی SQLite.
- **Implemented but Not Fully Tested:** migration شماره 0003 و مدیریت نشست سمت سرور در PostgreSQL، شرایط شبکه و محیط چندفرآیندی آزمایش نشده‌اند. سابقه توکن‌های چرخیده قبل از migration قابل بازیابی نیست؛ برای پوشش آن باید نشست‌های قدیمی با هماهنگی ابطال شوند.
- **Not Implemented:** rate limiting مشترک، security audit، RBAC سه‌نقشی و مجوزهای ریزدانه، تغییر/بازیابی رمز، غیرفعال‌سازی مدیریتی، پاک‌سازی نشست، مدیریت دستگاه، API client و مدیریت نشست Desktop، داشبورد واقعی، آزمون PostgreSQL و Windows.
- تغییرات: `models.py`, `routes.py`, migration 0003، تست‌ها، README و گزارش. APIهای جدید: GET/DELETE `/api/v1/auth/sessions`. داده کاربران حفظ می‌شود و migration افزایشی است.
- تست: ۱۱ تست موفق SQLite، یک هشدار deprecation؛ pip check موفق. PostgreSQL و Windows در این محیط موجود نیستند. هیچ تست بازیابی واقعی، تست امنیتی مستقل یا تست بار ۱۰ کاربر انجام نشده است.
- **نتیجه پذیرش: Not Accepted / In Progress.** تا رفع موارد فوق و آزمون‌ها به فاز یک وارد نشوید.

## گزارش اجرای نسخه ۳ — 2026-11-30
- **فاز صفر: Not Accepted / In Progress**. توسعه فازهای محصول آغاز نشده است.
- خط پایه: محیط مجازی موجود نبود؛ پس از ساخت venv تازه در Python 3.11.2 و نصب `requirements.txt`، ۱۱ تست موفق با یک هشدار deprecation. گزارش قبلی Python 3.13 بررسی نشده و عدم نصب pwdlib در آن محیط قابل تأیید یا رد نیست.
- **Implemented and Tested (SQLite):** جداسازی دیتابیس API برای هر تست؛ اجرای مستقل و با ترتیب تغییر یافته؛ محدودیت PostgreSQL هنگام تنظیم `NOVIN_ENV=production`؛ محافظ Bootstrap با کلید یکتا در تراکنش؛ پاک‌سازی دستی نشست و تاریخچه فقط پس از انقضا. هم‌زمانی Bootstrap با دو رشته SQLite تست شد، نه چند فرایند یا PostgreSQL.
- **Implemented but Not Fully Tested:** فایل `requirements-lock.txt` از محیط Linux/Python 3.11 استخراج و در venv تازه نصب شد؛ ۱۵ تست موفق، `pip check` موفق، یک هشدار deprecation. lock بدون hash است و PySide6/Windows و Python 3.13 را پوشش نمی‌دهد. پاک‌سازی زمان‌بندی داخلی ندارد و باید توسط scheduler خارجی اجرا و پایش شود. Bootstrap برای PostgreSQL آزمایش نشده است.
- **Not Implemented:** rate limiting اشتراکی، security audit، RBAC ریزدانه، تغییر/بازیابی رمز، فعال‌سازی مدیریتی کاربر، مدیریت دستگاه، API client و session Desktop، scheduler و داشبورد واقعی.
- **Blocked by External Dependency:** آزمون PostgreSQL، Redis و Backup/Restore PostgreSQL (ابزار/سرویس‌های لازم در این محیط یافت نشدند)؛ تست UI و نصب Windows (محیط Windows در دسترس نیست).
- تغییرات دیتابیس: migration افزایشی `0004_bootstrap_guard`؛ جداول موجود حذف یا تغییر داده نشده‌اند. API جدیدی اضافه نشده است.
- فایل‌های اصلی تغییرکرده: `tests/test_api.py`, `tests/conftest.py`, `tests/test_phase_zero.py`, `backend/bootstrap.py`, `backend/app/core/database.py`, `backend/app/models.py`, `backend/app/services/session_cleanup.py`, `migrations/env.py`, `migrations/versions/0004_bootstrap_guard.py`, `requirements-lock.txt`, `README.md` و مستندات وضعیت/تصمیمات.
- تست ناموفق: پیش از ساخت محیط مجازی فرمان `.venv/bin/python` وجود نداشت؛ بعد از نصب هیچ تست اجرایی شکست نخورد. آزمایش واقعی PostgreSQL، رقابت چندفرایندی، Windows، rate limit، امنیت مستقل، Backup/Restore و بار انجام نشده‌اند. امنیت و محصول برای استفاده عملیاتی تأیید نشده‌اند.
- قدم بعد: rate limiting مشترک و ثبت رویداد، RBAC، چرخه عمر کاربر و Desktop؛ سپس آزمایش PostgreSQL واقعی و Restore و احراز تمام معیارهای فاز صفر.

## ادامه نسخه ۴ — 2026-11-30
- **Implemented and Tested (فقط SQLite):** API برند دستی؛ ثبت مدیر، مشاهده کاربران واردشده، جست‌وجو، صفحه‌بندی، ویرایش با optimistic locking و سابقه تغییر در همان تراکنش. migration افزایشی 0005 روی SQLite و حفظ کاربر نسخه قبل تست شد. تست کلاینت HTTP هم با MockTransport و هم با Backend واقعی FastAPI درون‌فرایندی اجرا شد؛ ارتباط شبکه‌ای واقعی آزمایش نشده است.
- **Implemented but Not Fully Tested:** API client مستقل با ورود، تمدید و خروج در حافظه؛ جدول جست‌وجو و ثبت برند در PySide6. UI فقط ۵۰ نتیجه اول را نشان می‌دهد؛ ویرایش، تاریخچه و pagination در آن موجود نیست. نشست پس از بستن برنامه در سرور تا انقضا باقی می‌ماند. خطای Qt ناشی از نبود `libGL.so.1` مانع اجرای GUI شد؛ تست GUI با علت مشخص skip شده است. Windows آزمایش نشده است.
- **Not Implemented:** نقش‌ها و مجوزهای کامل، rate limiting، security audit، کاربران و بازیابی رمز، شرکت/محصول/نماینده، منشأ و تأیید داده، Crawl، PDF/OCR/AI، بازار، سرنخ، وظایف، داشبورد، گزارش، نصب‌کننده، backup/restore، امنیت و تست بار. سابقه برند در سطح DB append-only نیست و داده دستی به معنی استخراج یا تأیید خودکار نیست.
- **Blocked by External Dependency:** PostgreSQL و Redis واقعی، Windows و اتصال‌های بازار؛ تست و اتصال هیچ‌یک ادعا نمی‌شود.
- Files Changed: `backend/app/models.py`, `backend/app/api/brands.py`, `backend/app/main.py`, migration `0005_brands`, desktop API client و UI، تست‌ها و راهنماها. API و schema در `API_DOCUMENTATION.md` و migration مستند شده‌اند.
- Tests: Python 3.11/Linux: ۲۰ موفق، یک skip GUI به دلیل نبود libGL، یک هشدار deprecation؛ `pip check` موفق. PostgreSQL، Windows، نصب‌کننده، بار و امنیت مستقل آزمون نشده‌اند.
- Acceptance Results: فاز صفر و کل محصول **Not Accepted**. این نسخه نمونه‌ای محدود از قابلیت واقعی است و برای استفاده عملیاتی مناسب نیست.

## ادامه نسخه ۵ — 2026-11-30
- فاز صفر: **In Progress / Not Accepted**؛ سایر ماژول‌های محصول نیز آماده تحویل نیستند.
- **Tested با محدودیت:** محدودسازی Redis برای ورود بر اساس IP و حساب و تمدید بر اساس IP؛ اسکریپت atomic، زمان انقضا و خطای 429. Redis 7.2.7 محلی از سورس در محیط آزمایش ساخته شد؛ تست اشتراک بین پنج فرآیند، API، دو نمونه limiter و قطع ارتباط Redis انجام شد. این آزمون جایگزین امنیت مستقل، Redis چندسروری، TLS و تست بار نیست.
- **Implemented:** readiness برای اتصال DB و Redis و کنترل خطای 503؛ UI صفحه‌بندی برند اضافه شد ولی Qt و Windows اجرا نشدند.
- **Not Started / In Progress:** RBAC کامل، امنیت جامع و audit، سیاست و بازیابی رمز، worker، مدیریت کامل نشست، بانک محصولات و رقبا، crawler، OCR/AI، بازار، گزارش، بسته نصب و backup/restore همچنان باقی‌اند.
- **Blocked:** آزمون PostgreSQL، Windows و سرویس‌های خارجی واقعی در این محیط انجام نشده‌اند.
- فایل‌ها: `backend/app/core/rate_limit.py`, `backend/app/api/routes.py`, `backend/app/main.py`, `desktop/main.py`, تست‌ها، dependencies و راهنماها. تغییر schema یا API کسب‌وکار در این مرحله وجود ندارد؛ `/api/v1/ready` اضافه شده است.
- نتیجه: ۲۵ تست موفق، یک تست GUI skip به علت `libGL.so.1`، یک هشدار Starlette/AnyIO؛ آزمون SQLite و Redis محلی. پایداری Windows، PostgreSQL، نصب، بازیابی و امنیت محصول پذیرفته نیست.
