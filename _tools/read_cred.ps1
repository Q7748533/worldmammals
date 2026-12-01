$ErrorActionPreference = "Stop"
$src = @"
using System;
using System.Runtime.InteropServices;
using System.Text;

public class Cred {
  [StructLayout(LayoutKind.Sequential)]
  public struct CREDENTIAL {
    public uint Flags;
    public uint Type;
    public IntPtr TargetName;
    public IntPtr Comment;
    public System.Runtime.InteropServices.ComTypes.FILETIME LastWritten;
    public uint CredentialBlobSize;
    public IntPtr CredentialBlob;
    public uint Persist;
    public uint AttributeCount;
    public IntPtr Attributes;
    public IntPtr TargetAlias;
    public IntPtr UserName;
  }

  [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
  public static extern bool CredReadW(string target, uint type, uint flags, out IntPtr credential);

  [DllImport("advapi32.dll", SetLastError = true)]
  public static extern void CredFree(IntPtr cred);

  public static byte[] GetBlob(string target, uint type) {
    IntPtr ptr;
    if (!CredReadW(target, type, 0, out ptr)) return null;
    try {
      CREDENTIAL c = (CREDENTIAL)Marshal.PtrToStructure(ptr, typeof(CREDENTIAL));
      byte[] b = new byte[c.CredentialBlobSize];
      Marshal.Copy(c.CredentialBlob, b, 0, (int)c.CredentialBlobSize);
      return b;
    } finally { CredFree(ptr); }
  }
}
"@
Add-Type -TypeDefinition $src -Language CSharp

$blob = [Cred]::GetBlob("git:https://github.com", 1)
if ($null -eq $blob) { "not found"; exit 1 }

$utf8 = [System.Text.Encoding]::UTF8.GetString($blob)
$uni  = [System.Text.Encoding]::Unicode.GetString($blob)
$val  = if ($utf8 -match '^[\x20-\x7E]+$') { $utf8 } else { $uni }

"blob bytes : $($blob.Length)"
"decoded len: $($val.Length)"
"prefix     : $($val.Substring(0, [Math]::Min(12, $val.Length)))..."

$out = "D:\雷达\mammal\_tools\gh_cred.txt"
[System.IO.File]::WriteAllText($out, $val, [System.Text.Encoding]::UTF8)
"saved to   : $out"
