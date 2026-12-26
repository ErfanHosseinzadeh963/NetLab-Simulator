# NetLab-Simulator

### شبیه‌ساز گرافیکی شبکه برای یادگیری و تمرین عملی مفاهیم شبکه

[English Documentation](README.md) | **مستندات فارسی**

NetLab-Simulator یک شبیه‌ساز آموزشی شبکه مبتنی بر Python و PySide6 است که با هدف یادگیری عملی مفاهیم شبکه، تمرین دستورات Cisco-like CLI و آزمایش سناریوهای پایه شبکه توسعه داده شده است.

این پروژه محیطی گرافیکی برای ساخت توپولوژی شبکه فراهم می‌کند و امکان تعامل با دستگاه‌هایی مانند PC، Switch و Router را از طریق رابط گرافیکی و خط فرمان شبیه‌سازی‌شده فراهم می‌سازد.

---

## 📸 تصاویر پروژه

| نمای توپولوژی شبکه | محیط CLI روتر |
|---|---|
| ![Network Topology](screenshots/topology-overview.png) | ![Router CLI](screenshots/router-cli.png) |

| تنظیمات IP کامپیوتر | محیط دسکتاپ کامپیوتر |
|---|---|
| ![PC IP Configuration](screenshots/pc-ip-configuration.png) | ![PC Desktop](screenshots/pc-desktop-command-prompt.png) |

---

## ✨ امکانات اصلی

### 🖥️ رابط گرافیکی

- ساخت توپولوژی شبکه از طریق محیط گرافیکی
- افزودن دستگاه‌های PC، Switch و Router
- اتصال دستگاه‌ها و ایجاد ساختار شبکه
- مشاهده و مدیریت دستگاه‌های موجود در توپولوژی
- پنجره تنظیمات اختصاصی برای دستگاه‌ها

### 💻 رابط خط فرمان (CLI)

- رابط خط فرمان با دستورات الهام‌گرفته از Cisco IOS
- پشتیبانی از حالت‌های مختلف CLI:
  - User EXEC
  - Privileged EXEC
  - Global Configuration
  - Interface Configuration
  - VLAN Configuration
  - Line Configuration
- پشتیبانی از دستورات کوتاه‌شده و اختصاری
- مدیریت تنظیمات دستگاه‌ها
- ذخیره تنظیمات جاری در Startup Configuration

### 🔌 قابلیت‌های Switch

- ساخت و حذف VLAN
- تغییر نام VLAN
- تنظیم Access Port
- اختصاص پورت به VLAN مشخص
- پیکربندی Trunk Port
- تعیین VLANهای مجاز روی Trunk
- جداسازی منطقی ترافیک VLANها

### 🌐 قابلیت‌های Router و شبکه

- پیکربندی آدرس IP رابط‌های شبکه
- فعال و غیرفعال‌کردن Interface
- پشتیبانی از Static Routing
- مسیریابی بین شبکه‌های مختلف
- شبیه‌سازی ارتباط ICMP و دستور Ping
- شبیه‌سازی منطقی فرایند ARP
- نگهداری ARP Cache
- مشاهده جدول ARP
- شناسایی همسایگان با شبیه‌سازی CDP و LLDP

### 🔐 قابلیت‌های امنیتی

- احراز هویت محلی Console
- احراز هویت محلی خطوط VTY
- مدیریت کاربران محلی
- ذخیره رمزهای عبور به‌صورت Hash
- استفاده از PBKDF2-HMAC-SHA256 برای هش رمز عبور
- شبیه‌سازی دسترسی از طریق Telnet و SSH

> توجه: قابلیت SSH در این پروژه شبیه‌سازی آموزشی است و یک سرویس SSH واقعی یا ارتباط رمزنگاری‌شده ایجاد نمی‌کند.

---

## 🛠️ فناوری‌های استفاده‌شده

| فناوری | کاربرد |
|---|---|
| Python | منطق اصلی برنامه |
| PySide6 | رابط گرافیکی |
| Poetry | مدیریت وابستگی‌ها و محیط توسعه |
| Pytest | اجرای تست‌ها |
| Ruff | بررسی کیفیت کد |
| Git | مدیریت نسخه‌ها |

---

## 📋 پیش‌نیازها

- Linux
- Python 3.11 یا بالاتر
- Python کمتر از 3.16
- Poetry

---

## 🚀 نصب و اجرا

ابتدا مخزن پروژه را دریافت کنید:

```bash
git clone https://github.com/ErfanHosseinzadeh963/NetLab-Simulator.git
```

وارد پوشه پروژه شوید:

```bash
cd NetLab-Simulator
```

محیط مجازی Poetry را فعال و وابستگی‌ها را نصب کنید:

```bash
poetry config virtualenvs.in-project true
poetry install
```

اجرای برنامه:

```bash
poetry run python main.py
```

---

## 🧪 اجرای تست‌ها

برای اجرای تست‌های پروژه:

```bash
poetry run pytest -q
```

بررسی کیفیت کد:

```bash
poetry run ruff check src tests
```

بررسی خطاهای نحوی:

```bash
poetry run python -m compileall -q src tests
```

---

## ⌨️ نمونه دستورات CLI

برخی از دستورات قابل استفاده در محیط CLI:

### دستورات عمومی

```text
enable
configure terminal
show running-config
show startup-config
copy running-config startup-config
```

### تنظیمات Interface

```text
interface GigabitEthernet0/0
ip address 192.168.1.1 255.255.255.0
no shutdown
```

### مدیریت VLAN

```text
vlan 10
name SALES
exit
```

### تنظیم Access Port

```text
interface FastEthernet0/1
switchport mode access
switchport access vlan 10
```

### تنظیم Trunk Port

```text
interface GigabitEthernet0/1
switchport mode trunk
switchport trunk allowed vlan 10,20
```

### مشاهده اطلاعات شبکه

```text
show vlan brief
show ip interface brief
show ip route
show ip arp
show cdp neighbors
show lldp neighbors
```

---

## ⚠️ محدودیت‌های فعلی

NetLab-Simulator یک پروژه آموزشی در حال توسعه است. برخی قابلیت‌ها به‌صورت منطقی شبیه‌سازی شده‌اند و معادل پیاده‌سازی واقعی پروتکل‌ها در تجهیزات شبکه نیستند.

محدودیت‌های فعلی شامل موارد زیر هستند:

- پیاده‌سازی ARP به‌صورت منطقی و آموزشی است.
- SSH و Telnet سرویس واقعی شبکه نیستند.
- VLAN و Trunk به‌صورت منطقی شبیه‌سازی می‌شوند و تگ‌گذاری واقعی 802.1Q انجام نمی‌شود.
- پروتکل‌های مسیریابی پویا هنوز پیاده‌سازی نشده‌اند.
- DHCP و برخی قابلیت‌های پیشرفته شبکه در برنامه وجود ندارند.
- تعداد دستورات CLI و قابلیت‌های تجهیزات همچنان در حال توسعه است.

---

## 🗺️ برنامه توسعه آینده

قابلیت‌هایی که برای نسخه‌های آینده در نظر گرفته شده‌اند:

- توسعه قابلیت‌های Switching
- پیاده‌سازی جدول MAC Address
- توسعه شبیه‌سازی پروتکل‌های شبکه
- افزودن DHCP
- توسعه دستورات CLI
- پشتیبانی از پروتکل‌های مسیریابی پویا
- نمایش جزئیات بیشتر از جریان بسته‌های شبکه
- توسعه سناریوهای آموزشی
- افزایش پوشش تست‌ها

---

## 🎯 هدف پروژه

هدف اصلی NetLab-Simulator ایجاد محیطی ساده و کاربردی برای یادگیری مفاهیم شبکه، تمرین دستورات CLI و درک بهتر عملکرد تجهیزات شبکه است.

این پروژه با تمرکز بر یادگیری عملی مفاهیم Networking و توسعه تدریجی قابلیت‌ها ساخته شده است.

---

## 👨‍💻 مشارکت

پیشنهادها، گزارش خطاها و مشارکت در توسعه پروژه مورد استقبال قرار می‌گیرند.

برای مشاهده سورس کد و آخرین تغییرات:

[GitHub Repository](https://github.com/ErfanHosseinzadeh963/NetLab-Simulator)

---

**NetLab-Simulator**
ساخته‌شده برای یادگیری، آزمایش و شبیه‌سازی مفاهیم شبکه.