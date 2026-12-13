# check_lock.ps1 - authoritative lock state + wake monitor + capture
Add-Type -AssemblyName System.Drawing, System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class WTS {
  [DllImport("wtsapi32.dll", SetLastError=true)] public static extern bool WTSQuerySessionInformation(IntPtr h, int sessionId, int infoClass, out IntPtr buffer, out int bytesReturned);
  [DllImport("wtsapi32.dll")] public static extern void WTSFreeMemory(IntPtr ptr);
  [DllImport("user32.dll")] public static extern IntPtr SendMessageTimeout(IntPtr hWnd, uint Msg, IntPtr wParam, IntPtr lParam, uint flags, uint timeout, out IntPtr result);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll", CharSet=CharSet.Auto)] public static extern int GetWindowText(IntPtr h, System.Text.StringBuilder s, int n);
}
"@

$buf = [IntPtr]::Zero
$bytes = 0
$ok = [WTS]::WTSQuerySessionInformation([IntPtr]::Zero, -1, 25, [ref]$buf, [ref]$bytes)
if ($ok -and $bytes -ge 8) {
  $state = [System.Runtime.InteropServices.Marshal]::ReadInt32($buf, 4)
  if ($state -eq 0) { "WTS state: LOCKED (0)" }
  elseif ($state -eq 1) { "WTS state: UNLOCKED (1)" }
  else { "WTS state: $state (unknown)" }
  [WTS]::WTSFreeMemory($buf)
} else {
  "WTSQuery failed"
}

$res = [IntPtr]::Zero
[void][WTS]::SendMessageTimeout([IntPtr]0xFFFF, 0x0112, [IntPtr]0xF170, [IntPtr](-1), 2, 1000, [ref]$res)
"monitor wake sent"

$sb = New-Object System.Text.StringBuilder 256
[void][WTS]::GetWindowText([WTS]::GetForegroundWindow(), $sb, 256)
"foreground: [" + $sb.ToString() + "]  " + (Get-Date -Format 'HH:mm:ss')

Start-Sleep -Seconds 2
$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
$bmp.Save("$env:TEMP\state_wake.png")
$g.Dispose()
$bmp.Dispose()
"captured state_wake.png"
