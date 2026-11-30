param([string]$Script, [string]$Py = 'plain')
$ErrorActionPreference = 'Stop'
$dir = 'C:/Users/raimo/AppData/Local/Temp/claude/9c264588cf521d7a/b2148cc4-7ef7-4efa-b38d-01ce990bbccb/scratchpad/release/stage5/cross'
$env:OMP_NUM_THREADS = '1'; $env:OPENBLAS_NUM_THREADS = '1'; $env:MKL_NUM_THREADS = '1'
if ($Py -eq 'engine') {
  $exe = 'D:/worldparts-data/mutation/venv-branch/Scripts/python.exe'
  $args_ = @('-B', '-I', '-X', 'utf8', '-X', 'pycache_prefix=C:/Users/raimo/AppData/Local/Temp/claude/9c264588cf521d7a/b2148cc4-7ef7-4efa-b38d-01ce990bbccb/scratchpad/release/stage5/pycache', "$dir/$Script")
} else {
  $exe = 'C:/Users/raimo/AppData/Roaming/uv/python/cpython-3.12.13-windows-x86_64-none/python.exe'
  $args_ = @('-B', '-I', '-X', 'utf8', "$dir/$Script")
}
$o = "$dir/$Script.stdout.txt"; $e = "$dir/$Script.stderr.txt"
$p = Start-Process -FilePath $exe -ArgumentList $args_ -NoNewWindow -PassThru -RedirectStandardOutput $o -RedirectStandardError $e -WorkingDirectory $dir
try { $p.PriorityClass = 'Idle' } catch {}
$p.WaitForExit()
Get-Content $o -Raw
$err = Get-Content $e -Raw
if ($err) { Write-Output "--- stderr ---"; Write-Output $err }
Write-Output "exit $($p.ExitCode)"
