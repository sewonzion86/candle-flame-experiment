param(
  [string]$Port = 'COM9',
  [int]$Seconds = 30,
  [string]$Label = 'run',
  [double]$MaxT = 60
)
$ErrorActionPreference = 'Stop'
$inv = [Globalization.CultureInfo]::InvariantCulture
$dir = Join-Path $PSScriptRoot 'runs'; New-Item -ItemType Directory -Force $dir | Out-Null
$file = Join-Path $dir ('plume_{0}_{1}.csv' -f (Get-Date -Format 'yyyyMMdd_HHmmss'), ($Label -replace '[^\w-]', '_'))

$sp = New-Object System.IO.Ports.SerialPort $Port, 115200, 'None', 8, 'One'
$sp.DtrEnable = $true; $sp.ReadTimeout = 3000; $sp.NewLine = "`n"
try { $sp.Open() } catch { throw "Cannot open $Port. Close Arduino IDE's Serial Monitor and try again." }
$out = New-Object IO.StreamWriter $file; $out.WriteLine('t_s,P_Pa,T_C')
$t = New-Object 'Collections.Generic.List[double]'; $Pa = New-Object 'Collections.Generic.List[double]'; $Tc = New-Object 'Collections.Generic.List[double]'
$stopReason = "time ($Seconds s)"
Write-Host "Recording '$Label' for $Seconds s (auto-stop above $MaxT C)."
$clock = [Diagnostics.Stopwatch]::StartNew(); $lastShow = 0
try {
  while ($clock.Elapsed.TotalSeconds -lt $Seconds + 3) {
    $line = $null
    try { $line = $sp.ReadLine().Trim() } catch [TimeoutException] { Write-Warning 'No data - is gamma_logger uploaded?'; continue }
    if ($line -notmatch '^\d+,[\d.]+,[-\d.]+$') { if ($line -match 'ERROR') { throw $line }; continue }
    $f = $line.Split(',')
    $tsec = [double]::Parse($f[0], $inv) / 1000; $pp = [double]::Parse($f[1], $inv); $tempC = [double]::Parse($f[2], $inv)
    $t.Add($tsec); $Pa.Add($pp); $Tc.Add($tempC); $out.WriteLine($line)
    if ($clock.ElapsedMilliseconds - $lastShow -ge 500) {
      $lastShow = $clock.ElapsedMilliseconds
      Write-Host ('  {0,5:N1} s   T {1,6:N2} C   P {2,10:N1} Pa' -f ($tsec - $t[0]), $tempC, $pp)
    }
    if ($tempC -ge $MaxT) { $stopReason = "SENSOR TOO HOT ($tempC C) - move it higher or further to the side!"; break }
    if ($tsec - $t[0] -ge $Seconds) { break }
  }
} finally { $sp.Close(); $out.Close() }

if ($t.Count -lt 20) { Write-Warning 'Too little data.'; return }
function Get-Stats($a) { $m = ($a | Measure-Object -Average -Minimum -Maximum); $s = 0.0; foreach ($x in $a) { $s += ($x - $m.Average) * ($x - $m.Average) }; @{ mean = $m.Average; min = $m.Minimum; max = $m.Maximum; sd = [math]::Sqrt($s / ($a.Count - 1)) } }
$h = [int]($t.Count / 2)
$Ts = Get-Stats $Tc.GetRange($h, $Tc.Count - $h).ToArray(); $Ps = Get-Stats $Pa.GetRange($h, $Pa.Count - $h).ToArray()
$Tall = Get-Stats $Tc.ToArray()
$rate = 0.0; $k = [math]::Min(250, $t.Count - 1); $rate = ($Tc[$Tc.Count - 1] - $Tc[$Tc.Count - 1 - $k]) / ($t[$t.Count - 1] - $t[$t.Count - 1 - $k])
Write-Host ''
Write-Host "============ Plume result: $Label ============" -ForegroundColor Cyan
Write-Host ('  stopped by: {0}' -f $stopReason)
Write-Host ('  T start {0:N2} C   T end {1:N2} C   max {2:N2} C' -f $Tc[0], $Tc[$Tc.Count - 1], $Tall.max)
Write-Host ('  T second half: mean {0:N2} C, fluctuation sd {1:N3} C, still changing {2:N3} C/s' -f $Ts.mean, $Ts.sd, $rate)
Write-Host ('  P second half: mean {0:N1} Pa, fluctuation sd {1:N2} Pa' -f $Ps.mean, $Ps.sd)
if ([math]::Abs($rate) -gt 0.02) { Write-Host '  (temperature still drifting - the sensor board heats slowly; a longer run gets closer to the true plume temperature)' -ForegroundColor DarkYellow }
$sum = Join-Path $dir 'plume_summary.csv'
if (-not (Test-Path $sum)) { 'time,label,T_start,T_end,T_max,T_mean_2nd,T_sd_2nd,dTdt_end,P_mean_2nd,P_sd_2nd,stopped,file' | Set-Content $sum -Encoding ascii }
('{0},{1},{2:F2},{3:F2},{4:F2},{5:F2},{6:F3},{7:F3},{8:F1},{9:F2},{10},{11}' -f (Get-Date -Format 's'), $Label, $Tc[0], $Tc[$Tc.Count - 1], $Tall.max, $Ts.mean, $Ts.sd, $rate, $Ps.mean, $Ps.sd, ($stopReason -replace ',', ';'), (Split-Path $file -Leaf)) | Add-Content $sum -Encoding ascii
Write-Host "  saved $file"


