param([string]$Script, [string]$Which = "plain")
# Runs one script at IDLE priority, one thread, from this folder. Output goes to <script>.out.txt / .err.txt
$here = "C:\Users\raimo\AppData\Local\Temp\claude\9c264588cf521d7a\b2148cc4-7ef7-4efa-b38d-01ce990bbccb\scratchpad\release\stage5\cross-verify"
$env:OMP_NUM_THREADS = "1"; $env:OPENBLAS_NUM_THREADS = "1"; $env:MKL_NUM_THREADS = "1"
if ($Which -eq "engine") {
  $exe = "D:\worldparts-data\mutation\venv-branch\Scripts\python.exe"
  $args2 = @("-B", "-I", "-X", "utf8", "-X", "pycache_prefix=$here\pycache", "$here\$Script")
} else {
  $exe = "C:\Users\raimo\AppData\Roaming\uv\python\cpython-3.12.13-windows-x86_64-none\python.exe"
  $args2 = @("-B", "-I", "-X", "utf8", "$here\$Script")
}
$p = Start-Process -FilePath $exe -ArgumentList $args2 -WorkingDirectory $here -NoNewWindow -PassThru `
  -RedirectStandardOutput "$here\$Script.out.txt" -RedirectStandardError "$here\$Script.err.txt"
try { $p.PriorityClass = 'Idle' } catch {}
$p.WaitForExit()
Write-Output ("exit " + $p.ExitCode)
