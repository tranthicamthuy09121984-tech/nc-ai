# ===== NguyezCodex Installer =====
$ErrorActionPreference = "Stop"

$url    = "https://github.com/tranthicamthuy09121984-tech/nc-ai/releases/download/v0.3.0/techai.exe"
$zip    = "$env:TEMP\NguyezCodex.zip"
$folder = "$env:USERPROFILE\.nc-ai"

Write-Host "================================" -ForegroundColor Cyan
Write-Host "  NguyezCodex Installer" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""

# 1. Kiem tra curl
Write-Host "[1/6] Check curl..."
if (-not (Get-Command curl.exe -ErrorAction SilentlyContinue)) {
    Write-Host "The computer does not have curl.exe" -ForegroundColor Red
    pause; exit
}
Write-Host "      OK" -ForegroundColor Green

# 2. Tao thu muc .nc-ai
Write-Host "[2/6] Create new folder $folder ..."
if (-not (Test-Path $folder)) {
    New-Item -ItemType Directory -Path $folder | Out-Null
}
Write-Host "      OK" -ForegroundColor Green

# 3. Tai goi
Write-Host "[3/6] Download..."
curl.exe -L --fail --progress-bar -o $zip $url
if ($LASTEXITCODE -ne 0) {
    Write-Host "The process of creating failure" -ForegroundColor Red
    pause; exit
}
Write-Host "      Tai xong!" -ForegroundColor Green

# 4. Giai nen vao .nc-ai
Write-Host "[4/6] Dang giai nen vao .nc-ai..."
Expand-Archive -Path $zip -DestinationPath $folder -Force
Remove-Item $zip -Force
Write-Host "      OK" -ForegroundColor Green

# 5. Tim file chinh va tao lenh nc
Write-Host "[5/6] Create command..."
$main = Get-ChildItem $folder -Recurse -File |
    Where-Object { $_.Name -in @("nc.py","nc.bat","README.md") } |
    Select-Object -First 1

if ($main) {
    if ($main.Extension -eq ".py")  { $run = "@echo off`r`npython `"$($main.FullName)`" %*" }
    if ($main.Extension -eq ".ps1") { $run = "@echo off`r`npowershell -ExecutionPolicy Bypass -File `"$($main.FullName)`" %*" }
    if ($main.Extension -in @(".exe",".bat")) { $run = "@echo off`r`n`"$($main.FullName)`" %*" }
    Set-Content -Path "$folder\nc.cmd" -Value $run -Encoding ASCII
    Write-Host "      File chinh: $($main.FullName)" -ForegroundColor Green
} else {
    Write-Host "      Chua tim thay nc.py / nc.ps1 / nc.exe trong goi" -ForegroundColor Yellow
}

# 6. Add .nc-ai vao PATH
Write-Host "[6/6] Add .nc-ai to the Path..."
$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($userPath -notlike "*$folder*") {
    [Environment]::SetEnvironmentVariable("Path", "$userPath;$folder", "User")
    $env:Path += ";$folder"
}
Write-Host "      OK" -ForegroundColor Green

Write-Host ""
Write-Host "================================" -ForegroundColor Cyan
Write-Host "  Success" -ForegroundColor Green
Write-Host "  Folder: $folder"
Write-Host "  Open Terminal and type: nc"
Write-Host "================================" -ForegroundColor Cyan
pause
