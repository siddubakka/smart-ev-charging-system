# wb_interact.ps1 — drive + capture MySQL Workbench without desktop focus
# (works while the session lock screen is up: PrintWindow reads window
#  content, PostMessage feeds Qt key events straight to the window)
param(
  [Parameter(Mandatory = $true)][ValidateSet('find', 'shot', 'keys', 'click')]
  [string]$Action,
  [string]$Keys = '',          # e.g. '^+{ENTER}' SendKeys notation, translated to post messages
  [int]$X = 0, [int]$Y = 0,    # click coords (window-relative)
  [string]$Out = ''
)

Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @"
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
public class WB {
  public delegate bool EnumProc(IntPtr h, IntPtr lp);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr lp);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll", CharSet=CharSet.Auto)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint msg, IntPtr wp, IntPtr lp);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }

  public static IntPtr MainHwnd() {
    IntPtr found = IntPtr.Zero;
    EnumWindows(delegate(IntPtr h, IntPtr lp) {
      uint pid; GetWindowThreadProcessId(h, out pid);
      if (System.Diagnostics.Process.GetCurrentProcess().Id == 0) return true;
      var sb = new StringBuilder(512); GetWindowText(h, sb, 512);
      if (sb.ToString() == "MySQL Workbench" && IsWindowVisible(h)) { found = h; return false; }
      return true;
    }, IntPtr.Zero);
    return found;
  }

  // WM_KEYDOWN/UP with correct scan codes so Qt translates them properly
  public static void PostKey(IntPtr hwnd, byte vk, ushort scan, bool ext, bool down) {
    uint lp = (uint)(scan) | (ext ? 0x01000000u : 0u);
    if (!down) lp |= 0xC0000000u;          // transition + previous-state bits
    PostMessage(hwnd, down ? 0x0100u : 0x0101u, (IntPtr)vk, (IntPtr)lp);
  }
}
"@

function Get-WbHwnd {
  $procs = Get-Process MySQLWorkbench -ErrorAction Stop
  $target = $procs | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
  if (-not $target) { throw 'no main window' }
  return $target.MainWindowHandle
}

function Save-WbShot([IntPtr]$hwnd, [string]$path) {
  $r = New-Object WB+RECT
  [void][WB]::GetWindowRect($hwnd, [ref]$r)
  $w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top
  $bmp = New-Object System.Drawing.Bitmap $w, $h
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $hdc = $g.GetHdc()
  [void][WB]::PrintWindow($hwnd, $hdc, 2)
  $g.ReleaseHdc($hdc); $g.Dispose()
  $bmp.Save($path); $bmp.Dispose()
}

switch ($Action) {
  'find' { (Get-WbHwnd).ToString() }
  'shot' {
    if (-not $Out) { $Out = Join-Path $env:TEMP 'wb-shot.png' }
    Save-WbShot (Get-WbHwnd) $Out
    Write-Output $Out
  }
  'keys' {
    # Translate a SendKeys-style string into posted key messages.
    $hwnd = Get-WbHwnd
    # modifier tokens: ^ = ctrl, + = shift, % = alt
    $mods = @(); $i = 0
    while ($i -lt $Keys.Length -and '^+%'.Contains($Keys[$i])) {
      $mods += $Keys[$i]; $i++
    }
    $rest = $Keys.Substring($i)
    $map = @{
      '{ENTER}' = @{ vk = 0x0D; scan = 0x1C; ext = $true }
      '{ESC}'   = @{ vk = 0x1B; scan = 0x01; ext = $false }
      '{TAB}'   = @{ vk = 0x09; scan = 0x0F; ext = $false }
    }
    $seq = @()
    foreach ($m in $mods) {
      switch ($m) {
        '^' { $seq += ,@{ vk = 0x11; scan = 0x1D; ext = $false } }
        '+' { $seq += ,@{ vk = 0x10; scan = 0x2A; ext = $false } }
        '%' { $seq += ,@{ vk = 0x12; scan = 0x38; ext = $false } }
      }
    }
    if ($map.ContainsKey($rest)) { $seq += ,$map[$rest] }
    else { throw "unsupported key: $rest" }

    foreach ($k in $seq) { [WB]::PostKey($hwnd, [byte]$k.vk, [ushort]$k.scan, [bool]$k.ext, $true); Start-Sleep -Milliseconds 40 }
    Start-Sleep -Milliseconds 60
    for ($j = $seq.Count - 1; $j -ge 0; $j--) {
      $k = $seq[$j]; [WB]::PostKey($hwnd, [byte]$k.vk, [ushort]$k.scan, [bool]$k.ext, $false); Start-Sleep -Milliseconds 40
    }
    Write-Output "posted: $Keys"
  }
  'click' {
    $hwnd = Get-WbHwnd
    $lparam = ($Y -shl 16) -bor ($X -and 0xFFFF)
    [void][WB]::PostMessage($hwnd, 0x0200, [IntPtr]::Zero, [IntPtr]$lparam)  # WM_MOUSEMOVE
    Start-Sleep -Milliseconds 80
    [void][WB]::PostMessage($hwnd, 0x0201, [IntPtr]::Left, [IntPtr]$lparam)  # WM_LBUTTONDOWN
    Start-Sleep -Milliseconds 60
    [void][WB]::PostMessage($hwnd, 0x0202, [IntPtr]::Left, [IntPtr]$lparam)  # WM_LBUTTONUP
    Write-Output "clicked $X,$Y"
  }
}
