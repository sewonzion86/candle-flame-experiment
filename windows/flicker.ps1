param(
  [string]$Port = 'COM9',
  [int]$Seconds = 20,
  [string]$Label = 'run',
  [string]$Analyze = ''
)
$ErrorActionPreference = 'Stop'
$inv = [Globalization.CultureInfo]::InvariantCulture

if (-not ('FlickerDsp' -as [type])) {
Add-Type -TypeDefinition @'
using System;
public static class FlickerDsp {
  static void Fft(double[] re, double[] im) {
    int n = re.Length;
    for (int i = 1, j = 0; i < n; i++) {
      int bit = n >> 1;
      for (; (j & bit) != 0; bit >>= 1) j ^= bit;
      j ^= bit;
      if (i < j) { double t = re[i]; re[i] = re[j]; re[j] = t; t = im[i]; im[i] = im[j]; im[j] = t; }
    }
    for (int len = 2; len <= n; len <<= 1) {
      double ang = -2 * Math.PI / len;
      double wr = Math.Cos(ang), wi = Math.Sin(ang);
      for (int i = 0; i < n; i += len) {
        double cr = 1, ci = 0;
        for (int k = 0; k < len / 2; k++) {
          int a = i + k, b = i + k + len / 2;
          double xr = re[b] * cr - im[b] * ci, xi = re[b] * ci + im[b] * cr;
          re[b] = re[a] - xr; im[b] = im[a] - xi; re[a] += xr; im[a] += xi;
          double nr = cr * wr - ci * wi; ci = cr * wi + ci * wr; cr = nr;
        }
      }
    }
  }
  // Welch PSD (one-sided, units^2/Hz), Hann window, 50% overlap, per-segment mean removed.
  public static double[] Welch(double[] x, int nseg, double fs) {
    double[] w = new double[nseg]; double s2 = 0;
    for (int i = 0; i < nseg; i++) { w[i] = 0.5 - 0.5 * Math.Cos(2 * Math.PI * i / nseg); s2 += w[i] * w[i]; }
    double[] psd = new double[nseg / 2 + 1]; int count = 0;
    for (int start = 0; start + nseg <= x.Length; start += nseg / 2) {
      double m = 0; for (int i = 0; i < nseg; i++) m += x[start + i]; m /= nseg;
      double[] re = new double[nseg], im = new double[nseg];
      for (int i = 0; i < nseg; i++) re[i] = (x[start + i] - m) * w[i];
      Fft(re, im);
      for (int k = 0; k <= nseg / 2; k++) {
        double p = (re[k] * re[k] + im[k] * im[k]) / (fs * s2);
        if (k > 0 && k < nseg / 2) p *= 2;
        psd[k] += p;
      }
      count++;
    }
    for (int k = 0; k < psd.Length; k++) psd[k] /= Math.Max(1, count);
    return psd;
  }
}
'@
}

function Measure-Flicker([double[]]$x, [double]$fs, [string]$label, [string]$file) {
  $n = $x.Count
  if ($n -lt 4096) { Write-Warning "Only $n samples - record at least 5 s."; return }
  $nseg = 4096; if ($n -ge 3 * 8192) { $nseg = 8192 }
  $psd = [FlickerDsp]::Welch($x, $nseg, $fs)
  $df = $fs / $nseg
  $bin = { param($f) [int][math]::Round($f / $df) }

  $mean = ($x | Measure-Object -Average).Average
  $pw = 0.0; for ($k = (& $bin 1); $k -le (& $bin 40); $k++) { $pw += $psd[$k] * $df }
  $rms = [math]::Sqrt($pw)

  $k0 = & $bin 2; $k1 = & $bin 40; $kp = $k0
  for ($k = $k0; $k -le $k1; $k++) { if ($psd[$k] -gt $psd[$kp]) { $kp = $k } }
  $a = $psd[$kp - 1]; $b = $psd[$kp]; $c = $psd[$kp + 1]
  $den = $a - 2 * $b + $c; $off = 0.0; if ($den -ne 0) { $off = 0.5 * ($a - $c) / $den }
  $off = [math]::Max(-0.5, [math]::Min(0.5, $off))
  $fpk = ($kp + $off) * $df
  $band = @(); for ($k = $k0; $k -le $k1; $k++) { $band += $psd[$k] }
  $median = ($band | Sort-Object)[[int]($band.Count / 2)]
  $w = [int][math]::Ceiling(1.0 / $df)
  $side = [math]::Max($psd[[math]::Max(1, $kp - $w)], $psd[$kp + $w])
  if ($kp -le $k0 + 1 -or $kp -ge $k1 - 1 -or $b -lt 3 * $side) { $prom = 1.0 } else { $prom = $b / [math]::Max($median, 1e-12) }
  $pp = 0.0; for ($k = [math]::Max(1, (& $bin ($fpk - 1))); $k -le (& $bin ($fpk + 1)); $k++) { $pp += $psd[$k] * $df }
  $pkRms = [math]::Sqrt($pp)

  $mainsFreq = 0; $mainsRms = 0.0
  foreach ($mf in 50, 60, 100, 120) {
    if ($mf + 2 -lt $fs / 2) {
      $p = 0.0; for ($k = (& $bin ($mf - 1)); $k -le (& $bin ($mf + 1)); $k++) { $p += $psd[$k] * $df }
      if ([math]::Sqrt($p) -gt $mainsRms) { $mainsRms = [math]::Sqrt($p); $mainsFreq = $mf }
    }
  }

  if ($pkRms -lt 0.5) { $verdict = 'peak too small (< 0.5 counts) - sensor noise, not flame flicker'; $prom = [math]::Min($prom, 1.0) }
  elseif ($prom -ge 10) { $verdict = 'CLEAR periodic flicker' }
  elseif ($prom -ge 4) { $verdict = 'weak periodic flicker' }
  else { $verdict = 'no periodic flicker (steady flame or random wobble)' }

  Write-Host ''
  Write-Host ("============ Flicker result: $label ============") -ForegroundColor Cyan
  Write-Host ('  samples {0}  ({1:N1} s at {2:N1} Hz)   mean level {3:N0} / 1023' -f $n, ($n / $fs), $fs, $mean)
  Write-Host ('  flicker strength (1-40 Hz RMS)   {0,7:N2} counts  ({1:N2}% of mean)' -f $rms, (100 * $rms / [math]::Max($mean, 1)))
  Write-Host ('  dominant frequency               {0,7:N2} Hz' -f $fpk) -ForegroundColor Green
  Write-Host ('  peak sharpness (peak/background) {0,7:N1} x   -> {1}' -f $prom, $verdict)
  Write-Host ('  RMS in the peak (+/-1 Hz)        {0,7:N2} counts' -f $pkRms)
  if ($mainsRms -gt 0.5 * [math]::Max($rms, 0.5)) {
    Write-Warning ("Strong {0} Hz signal ({1:N1} counts): room lights or a phone screen are reaching the sensor. Turn LED/tube lights off or shield the sensor." -f $mainsFreq, $mainsRms)
  }
  if ($mean -lt 15 -or $mean -gt 1008) { Write-Warning 'Signal is at the end of its range (saturated). Move the sensor further from / closer to the flame.' }

  Write-Host ''
  Write-Host '  spectrum (amplitude per 1 Hz band)'
  $amps = @(); for ($f = 1; $f -le 30; $f++) {
    $p = 0.0; for ($k = (& $bin ($f - 0.5)); $k -lt (& $bin ($f + 0.5)); $k++) { $p += $psd[$k] * $df }; $amps += [math]::Sqrt($p)
  }
  $mx = ($amps | Measure-Object -Maximum).Maximum; if ($mx -le 0) { $mx = 1 }
  for ($f = 1; $f -le 30; $f++) {
    $len = [int][math]::Round(50 * $amps[$f - 1] / $mx)
    $mark = ''; if ([math]::Abs($f - $fpk) -lt 0.5) { $mark = ' <- peak' }
    Write-Host ('  {0,3} Hz |{1}{2}' -f $f, ('#' * $len), $mark)
  }

  $sumFile = Join-Path (Join-Path $PSScriptRoot 'runs') 'flicker_summary.csv'
  if (-not (Test-Path $sumFile)) { 'time,label,peak_hz,sharpness,flicker_rms,peak_rms,mean_level,fs,file' | Set-Content $sumFile -Encoding ascii }
  ('{0},{1},{2:F2},{3:F1},{4:F2},{5:F2},{6:F0},{7:F1},{8}' -f (Get-Date -Format 's'), $label, $fpk, $prom, $rms, $pkRms, $mean, $fs, (Split-Path $file -Leaf)).Replace(',,', ',') |
    Add-Content $sumFile -Encoding ascii
  Write-Host ''
  Write-Host "  summary appended to $sumFile"
}

function Read-FlickerCsv([string]$file) {
  $lines = Get-Content $file
  $fs = 1000.0
  if ($lines[0] -match 'fs=([\d.]+)') { $fs = [double]::Parse($Matches[1], $inv) }
  $vals = New-Object 'Collections.Generic.List[double]'
  foreach ($l in $lines) { if ($l -match '^\d+$') { $vals.Add([double]$l) } }
  , @($vals.ToArray(), $fs)
}

function Start-FlickerLog {
  $dir = Join-Path $PSScriptRoot 'runs'
  New-Item -ItemType Directory -Force $dir | Out-Null
  $safe = ($Label -replace '[^\w-]', '_')
  $file = Join-Path $dir ('flicker_{0}_{1}.csv' -f (Get-Date -Format 'yyyyMMdd_HHmmss'), $safe)

  $sp = New-Object System.IO.Ports.SerialPort $Port, 115200, 'None', 8, 'One'
  $sp.DtrEnable = $true; $sp.ReadBufferSize = 65536
  try { $sp.Open() } catch { throw "Cannot open $Port. Close Arduino IDE's Serial Monitor and try again." }

  $vals = New-Object 'Collections.Generic.List[double]'
  $marks = New-Object 'Collections.Generic.List[double[]]'
  $buf = ''; $started = $false; $pre = 0
  Write-Host "Recording '$Label' for $Seconds s. Keep still - no moving, no breathing toward the flame."
  $clock = [Diagnostics.Stopwatch]::StartNew(); $lastShow = 0; $tStart = $null
  try {
    while ($true) {
      Start-Sleep -Milliseconds 40
      $buf += $sp.ReadExisting()
      $nl = $buf.LastIndexOf("`n"); if ($nl -lt 0) { continue }
      $chunk = $buf.Substring(0, $nl); $buf = $buf.Substring($nl + 1)
      foreach ($raw in $chunk.Split("`n")) {
        $l = $raw.Trim()
        if (-not $l) { continue }
        if ($l.Contains('#') -or $l.Contains('flicker_logger')) { $started = $true; continue }
        if (-not $started) { $pre++; if ($pre -gt 1500) { $started = $true }; continue }
        if ($l[0] -eq 'T') { $marks.Add([double[]]@($vals.Count, [double]$l.Substring(1))); continue }
        $v = 0; if ([int]::TryParse($l, [ref]$v)) { $vals.Add($v) }
      }
      if ($started -and $null -eq $tStart) { $tStart = $clock.Elapsed.TotalSeconds }
      if ($started -and $clock.ElapsedMilliseconds - $lastShow -ge 500 -and $vals.Count -gt 300) {
        $lastShow = $clock.ElapsedMilliseconds
        $recent = $vals.GetRange($vals.Count - 300, 300)
        $mn = ($recent | Measure-Object -Minimum -Maximum -Average)
        Write-Host -NoNewline ("`r  {0,5:N1} s   level {1,6:N0}   last 0.3 s min {2,4} max {3,4}   " -f ($clock.Elapsed.TotalSeconds - $tStart), $mn.Average, $mn.Minimum, $mn.Maximum)
      }
      if ($null -ne $tStart -and ($clock.Elapsed.TotalSeconds - $tStart) -ge $Seconds) { break }
      if ($clock.Elapsed.TotalSeconds -gt $Seconds + 10 -and -not $started) { throw 'No data from the Nano. Is flicker_logger uploaded?' }
    }
  } finally { $sp.Close() }
  Write-Host ''

  $fs = 1000.0
  if ($marks.Count -ge 3) {
    $first = $marks[1]; $last = $marks[$marks.Count - 1]
    $fs = ($last[0] - $first[0]) / (($last[1] - $first[1]) / 1000.0)
  }
  $sb = New-Object Text.StringBuilder
  [void]$sb.AppendLine(('# fs={0:F2} label={1}' -f $fs, $Label))
  foreach ($v in $vals) { [void]$sb.AppendLine([string][int]$v) }
  [IO.File]::WriteAllText($file, $sb.ToString())
  Write-Host ("Saved {0} samples ({1:N2} Hz measured) to {2}" -f $vals.Count, $fs, $file)
  Measure-Flicker $vals.ToArray() $fs $Label $file
}

if ($Analyze) {
  $d = Read-FlickerCsv $Analyze
  $lab = $Label; if ($lab -eq 'run') { $lab = [IO.Path]::GetFileNameWithoutExtension($Analyze) }
  Measure-Flicker $d[0] $d[1] $lab $Analyze
} else { Start-FlickerLog }
