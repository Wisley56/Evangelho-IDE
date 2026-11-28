# Gera dist\EvangelhoIDE.exe (IDE em um único executável, com ícone e exemplos).
# Uso:  powershell -ExecutionPolicy Bypass -File gerar_exe.ps1

py -m pip install --user --quiet pyinstaller
py -m PyInstaller --noconfirm --clean --onefile --windowed `
    --name EvangelhoIDE `
    --icon ide/assets/icone.ico `
    --add-data "exemplos;exemplos" `
    --add-data "ide/assets;ide/assets" `
    --exclude-module PIL --exclude-module numpy `
    evangelho_ide.py

if ($?) { Write-Host "`nPronto: dist\EvangelhoIDE.exe" -ForegroundColor Yellow }
