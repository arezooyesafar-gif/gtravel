# نصب فرم سفرنامه در IIS

بسته `GTravel-Travelogue-IIS.zip` برای سایت GTravel روی IIS آماده شده است. این به‌روزرسانی کد فرم، نمایش سفرنامه و مهاجرت افزودن فیلدهای جدید را منتقل می‌کند. سفرنامه‌های فعلی و ایمیل‌های قبلی در دیتابیس حفظ می‌شوند.

۱. ZIP را روی دسکتاپ سرور کپی کنید و PowerShell ISE را با Run as administrator باز کنید.

۲. این کد را در قسمت سفید بالا پیست کنید و Ctrl+A و سپس F8 بزنید.

```powershell
$desktop = [Environment]::GetFolderPath('Desktop')
$zip = Join-Path $desktop 'GTravel-Travelogue-IIS.zip'
$folder = Join-Path $desktop 'GTravel-Travelogue'
Expand-Archive -LiteralPath $zip -DestinationPath $folder -Force -ErrorAction Stop
$installer = Join-Path $folder 'Update-Travelogue.ps1'
Unblock-File -LiteralPath $installer
& $installer -Check
```

۳. پس از دیدن `CHECK PASSED`، در بخش آبی پایین این دستور را با Enter اجرا کنید.

```powershell
& $installer
```

هنگام نصب، App Pool سایت ممکن است موقتاً متوقف شود. مسیر پشتیبان فایل‌ها کنار `Backup` چاپ می‌شود. پس از `UPDATE COMPLETE` و بازگشت خط `PS ...>` صفحه زیر را باز کنید و Ctrl+F5 بزنید. [فرم سفرنامه سایت](https://arezoosafar.com/memories#memory-submission)

اگر بررسی یا نصب متوقف شد، خط `STOPPED` یا متن خطای آخر را برای بررسی بفرستید. اگر `ALREADY INSTALLED` دیدید، فرم را مستقیم در سایت بررسی کنید.

## بازیابی فایل‌های قبلی

در همان پنجره PowerShell مسیر چاپ‌شده کنار `Backup` را به فرمان زیر بدهید. این فرمان فایل‌ها را بازیابی می‌کند. فیلدهای اضافه‌شده به دیتابیس باقی می‌مانند تا اطلاعات ثبت‌شده حذف نشود.

```powershell
& $installer -RestoreBackup 'C:\Users\Administrator\GTravel-backups\travelogue-...'
```
