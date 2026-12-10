# status.ps1: writes the progress file for Mads's render-queue progress bar every ~2 minutes while a render runs.
# Never touches the render. Stop it with Ctrl+C (or let it end: it stops by itself once all frames exist).
#   powershell -ExecutionPolicy Bypass -File status.ps1 -Job "Launch showcase" -Out ..\blender\out -Total 1005 -Shots 9
param([string]$Job, [string]$Out, [int]$Total, [int]$Shots, [string]$Stage = "Rendering shots", [string]$Note = "")
$dir = "C:\Users\madso\OneDrive\Afgiftsklage\Video\render-status"
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$started = Get-Date
$first = $null; $firstN = 0
while ($true) {
  $files = @(Get-ChildItem -Path $Out -Recurse -Filter *.jpg -ErrorAction SilentlyContinue | Where-Object { $_.Length -gt 0 })
  $n = $files.Count
  $done = @(Get-ChildItem -Path $Out -Directory -ErrorAction SilentlyContinue | Where-Object { (Get-ChildItem $_.FullName -Filter *.jpg).Count -gt 0 }).Count
  $now = Get-Date
  if ($n -gt 0 -and $null -eq $first) { $first = $now; $firstN = $n }
  $eta = $null
  if ($null -ne $first -and $n -gt $firstN) {
    $spf = ($now - $first).TotalSeconds / ($n - $firstN)
    $eta = $now.AddSeconds($spf * ($Total - $n)).ToString("yyyy-MM-ddTHH:mm:sszzz")
  }
  $o = [ordered]@{ job = $Job; stage = $Stage; frames_done = $n; frames_total = $Total; shots_done = $done; shots_total = $Shots;
    started = $started.ToString("yyyy-MM-ddTHH:mm:sszzz"); updated = $now.ToString("yyyy-MM-ddTHH:mm:sszzz"); eta = $eta; note = $Note }
  $tmp = Join-Path $dir "current.json.tmp"
  ($o | ConvertTo-Json -Compress) | Out-File -FilePath $tmp -Encoding utf8
  Move-Item -Force $tmp (Join-Path $dir "current.json")
  if ($n -ge $Total) { break }
  Start-Sleep -Seconds 120
}
