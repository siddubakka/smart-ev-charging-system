# keepalive.ps1 - nudges the cursor every 20s so Windows never auto-locks
# or turns the display off while automated work is in progress.
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class KA {
  [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, int d, IntPtr e);
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X; public int Y; }
}
"@
while ($true) {
  $p = New-Object KA+POINT
  [void][KA]::GetCursorPos([ref]$p)
  [void][KA]::SetCursorPos(($p.X + 2), $p.Y)
  [void][KA]::mouse_event(1, 0, 0, 0, [IntPtr]::Zero)
  Start-Sleep -Milliseconds 120
  [void][KA]::SetCursorPos($p.X, $p.Y)
  [void][KA]::mouse_event(1, 0, 0, 0, [IntPtr]::Zero)
  Start-Sleep -Seconds 20
}
