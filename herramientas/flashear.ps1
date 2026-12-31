# Graba el teclado K530. Sin -Grabar no escribe nada.
#   flashear.ps1 -Verificar                  revisa archivos y qué hay conectado, no le manda nada al teclado
#   flashear.ps1 -Identificar                pasa el teclado a modo de grabación y lee el chip (no borra nada)
#   flashear.ps1 -Grabar nuevo | fabrica     pide confirmación y graba, solo si el chip es el esperado
# El grabador (SonixFlasherC) y el firmware de fábrica se bajan de sus sitios originales y se comprueban antes de usarlos.
param([switch]$Verificar, [switch]$Identificar, [ValidateSet('nuevo','fabrica')][string]$Grabar)
$ErrorActionPreference = 'Stop'
$raiz = Split-Path $PSScriptRoot
$flasher = Join-Path $raiz 'descargas\flasher\sonixflasher.exe'
$flasherSha = '741a87eb5ada23e7b6380d9b07b74fdce0ecc8a9e807a29b8f72415d73deeed6'
$flasherZip = @{ url = 'https://github.com/SonixQMK/SonixFlasherC/releases/download/3.1.0/sonixflasher-windows-x86_64.zip'; sha = '2958ca8de3021bf96d5c900b6bb5021a2d4c1a528d8da2516598fd067bbf0619' }
$archivos = @{
    nuevo   = @{ ruta = "$raiz\firmware\k530_luces.bin";        sha = '349168d0c1fae35d22e41350a8e93e0933f31120dc437ee5ca40be1d26535470' }
    fabrica = @{ ruta = "$raiz\firmware\k530_fabrica_1.06.bin"; sha = '46a65c95e1191c864b6e8368a298cd386406f052b9fd01fac96bd999a231c4cc'
                 url = 'https://raw.githubusercontent.com/SonixQMK/Mechanical-Keyboard-Database/13f78cb0292675f202218f1e7249bc2bd83a1ee8/stockFWs/Redragon/240B/Redragon_K530_RGB_240B.bin' }
}
function Get-Bajada([string]$Url, [string]$Destino, [string]$Sha) {
    New-Item -ItemType Directory -Force (Split-Path $Destino) | Out-Null
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $ProgressPreference = 'SilentlyContinue'
    Write-Host "Bajando $Url"
    Invoke-WebRequest -UseBasicParsing $Url -OutFile "$Destino.parcial"
    if ((Get-FileHash "$Destino.parcial" -Algorithm SHA256).Hash -ne $Sha) { Remove-Item "$Destino.parcial"; throw 'Lo que se bajó no es lo esperado. No se graba nada.' }
    Move-Item -Force "$Destino.parcial" $Destino
}
function Initialize-Flasher {
    if (-not (Test-Path $flasher)) {
        $zip = Join-Path (Split-Path $flasher) 'sonixflasher-windows-x86_64.zip'
        Get-Bajada $flasherZip.url $zip $flasherZip.sha
        Expand-Archive -Force $zip (Split-Path $flasher)
    }
    if ((Get-FileHash $flasher -Algorithm SHA256).Hash -ne $flasherSha) { throw 'El programa grabador no es el que se verificó. No se graba nada.' }
}
function Test-Usb([string]$ProductId) { [bool](Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object InstanceId -like "USB\VID_0C45&PID_$ProductId\*") }
function Wait-Usb([string]$ProductId, [int]$Segundos) {
    $fin = (Get-Date).AddSeconds($Segundos)
    while ((Get-Date) -lt $fin) { if (Test-Usb $ProductId) { return $true }; Start-Sleep -Milliseconds 400 }
    return $false
}
function Test-Archivo([string]$Cual) {
    $a = $archivos[$Cual]
    if (-not (Test-Path $a.ruta)) {
        if (-not $a.url) { throw "Falta el archivo $($a.ruta)" }
        Get-Bajada $a.url $a.ruta $a.sha
    }
    if ((Get-FileHash $a.ruta -Algorithm SHA256).Hash -ne $a.sha) { throw "El archivo de firmware '$Cual' no es el que se verificó. No se graba nada." }
    if ((Get-Item $a.ruta).Length -ne 65536) { throw "El firmware '$Cual' no mide 64 KB. No se graba nada." }
}
function Get-InfoGrabacion([string]$ProductId, [switch]$Reiniciar) {
    # Solo consulta. El flasher informa por stderr; cmd lo une a stdout sin que PowerShell lo tome como error.
    $extra = if ($Reiniciar) { '-r evision' } else { '' }
    $texto = (cmd /c "`"$flasher`" -v 0c45/$ProductId $extra -i 2>&1" | Out-String)
    if ($LASTEXITCODE -eq 0) { return $texto }
    return ''
}
function Enter-ModoGrabacion {
    # Devuelve el identificador con el que responde. Con el firmware de fábrica 1.10 sigue siendo 5004;
    # desde QMK o con la memoria vacía aparece como 7040.
    if (Test-Usb '7040') { return '7040' }
    if (-not (Test-Usb '5004')) { throw 'No veo el K530 por USB. Conectalo con el cable.' }
    if (Get-InfoGrabacion '5004') { return '5004' }
    Write-Host 'Pidiendo al teclado que entre en modo de grabación (deja de escribir)...'
    if (Get-InfoGrabacion '5004' -Reiniciar) { return '5004' }
    if (Wait-Usb '7040' 10) { return '7040' }
    throw 'El teclado no entró en modo de grabación. No se escribió nada: desenchufalo y volvelo a enchufar.'
}
function Test-Chip([string]$ProductId) {
    $info = Get-InfoGrabacion $ProductId
    Write-Host $info
    if ($info -notmatch 'Device:\s+SN32F24XB\b' -or $info -notmatch 'ROM size:\s+64 KB') {
        throw 'El chip no es el SN32F248B esperado. No se escribió nada: desenchufá y volvé a enchufar el teclado.'
    }
    Write-Host 'Chip confirmado: familia SN32F240B, 64 KB.'
}

if (-not ($Verificar -or $Identificar -or $Grabar)) { Get-Content $PSCommandPath -TotalCount 5 -Encoding UTF8; return }
Initialize-Flasher
if ($Verificar) {
    'nuevo', 'fabrica' | ForEach-Object { Test-Archivo $_; Write-Host "Archivo '$_': correcto" }
    Write-Host "Flasher: $(& $flasher -V)"
    Write-Host "K530 en uso normal (0C45:5004): $(Test-Usb '5004')"
    Write-Host "K530 en modo de grabación (0C45:7040): $(Test-Usb '7040')"
    return
}
if ($Identificar -or $Grabar) {
    if ($Grabar) {
        Test-Archivo $Grabar
        Write-Host ''
        Write-Host 'Vas a reemplazar el programa interno del teclado Redragon K530 (USB 0C45:5004).'
        Write-Host 'El firmware que tiene ahora no se puede copiar antes. Para volver atrás existe la versión de fábrica 1.06.'
        Write-Host 'Es bajo tu responsabilidad. No desenchufes el teclado mientras graba: tarda menos de un minuto.'
        if ((Read-Host 'Para seguir, escribí GRABAR') -ne 'GRABAR') { Write-Host 'No se tocó nada.'; return }
    }
    $id = Enter-ModoGrabacion
    Test-Chip $id
}
if ($Grabar) {
    Write-Host 'Grabando. No desenchufes el teclado.'
    & $flasher -v "0c45/$id" -f $archivos[$Grabar].ruta | Out-Host
    if ($LASTEXITCODE -ne 0) { throw 'La grabación falló. NO desenchufes el teclado: sigue en modo de grabación y se puede reintentar.' }
    if (Wait-Usb '5004' 15) { Write-Host 'Listo: el teclado volvió a aparecer.' } else { Write-Host 'Grabado y verificado, pero el teclado no reapareció solo. Desenchufalo y volvelo a enchufar.' }
}
