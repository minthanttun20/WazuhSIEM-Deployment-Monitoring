# SIMULATED infostealer behavior for detection testing. No real credential access,
# no network exfiltration, no real malware code. Touches only dummy test files.

Write-Host "[fake_stealer] Starting simulated run..." -ForegroundColor Yellow

# 1. Simulate persistence via Run key (same technique as your T1547.001 test)
$fakePayload = "C:\Windows\System32\calc.exe"
reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "ChromeUpdaterSvc" /t REG_SZ /d $fakePayload /f

# 2. Simulate "browser data" access by touching dummy files, not real browser profiles
$fakeBrowserDir = "$env:TEMP\fake_browser_data"
New-Item -ItemType Directory -Path $fakeBrowserDir -Force | Out-Null
"fake_cookie_value=12345" | Set-Content "$fakeBrowserDir\Cookies.sqlite"
"fake_login_data" | Set-Content "$fakeBrowserDir\Login Data"
Copy-Item "$fakeBrowserDir\Cookies.sqlite" "$fakeBrowserDir\Cookies_copy.sqlite"

# 3. Simulate staging/archiving stolen data (just zips the dummy folder)
Compress-Archive -Path $fakeBrowserDir -DestinationPath "$env:TEMP\fake_staged_data.zip" -Force

# 4. Simulate discovery commands (real Windows commands, no payload)
whoami /all | Out-Null
systeminfo | Out-Null

Write-Host "[fake_stealer] Done. Cleaning up in 10 seconds unless you Ctrl+C..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

# Cleanup
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "ChromeUpdaterSvc" /f
Remove-Item $fakeBrowserDir -Recurse -Force
Remove-Item "$env:TEMP\fake_staged_data.zip" -Force
Write-Host "[fake_stealer] Cleanup done." -ForegroundColor Green