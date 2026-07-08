Set-Location 'C:\Users\Vignesh.Selvaraju\OneDrive - Apexon\Desktop\Swing Setup'
while ($true) {
  $proc = Get-Process -Name 'cloudflared' -ErrorAction SilentlyContinue
  if (-not $proc) {
    Start-Process -FilePath '.\cloudflared.exe' -ArgumentList 'tunnel --url http://127.0.0.1:8501' -WindowStyle Hidden
  }
  Start-Sleep -Seconds 30
}
