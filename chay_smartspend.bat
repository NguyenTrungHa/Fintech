@echo off
chcp 65001 >nul
cd /d "%~dp0"
setlocal
rem Mot so phan mem (vi du PostgreSQL) dat bien tro toi file chung chi khong ton tai, lam pip bao loi TLS.
rem Chi bo qua bien tro sai, trong rieng cua so nay. Viec kiem tra chung chi van bat.
for %%V in (CURL_CA_BUNDLE REQUESTS_CA_BUNDLE SSL_CERT_FILE PIP_CERT) do call :check_cert %%V
if not exist ".venv\Scripts\python.exe" (
    echo Lan dau chay: dang cai dat, can Internet, cho vai phut...
    py -m venv .venv
    if errorlevel 1 (
        echo Khong tao duoc moi truong Python. Hay cai Python 3.10 tro len.
        pause
        exit /b 1
    )
)
.venv\Scripts\python.exe -c "import fastapi, uvicorn, tzdata" >nul 2>&1
if errorlevel 1 (
    .venv\Scripts\python.exe -m pip install -r backend\requirements.txt
    if errorlevel 1 (
        echo Cai thu vien that bai. Kiem tra Internet roi chay lai.
        pause
        exit /b 1
    )
)
.venv\Scripts\python.exe run.py
pause
exit /b 0

:check_cert
if not defined %1 exit /b 0
call set "cert_path=%%%1%%"
set "cert_path=%cert_path:"=%"
if exist "%cert_path%" exit /b 0
echo Bo qua bien %1 vi tro toi file khong ton tai: "%cert_path%"
set "%1="
exit /b 0
