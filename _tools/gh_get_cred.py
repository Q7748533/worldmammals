"""Recover the GitHub token from the Windows credential store into %TEMP%.

gh_push.py reads %TEMP%\\gh_cred.txt, and the sandbox's TEMP directory changes
between sessions, so the token has to be re-extracted rather than copied.
"""
import ctypes
import ctypes.wintypes as wt
import os
import sys


class CREDENTIAL(ctypes.Structure):
    _fields_ = [
        ("Flags", wt.DWORD),
        ("Type", wt.DWORD),
        ("TargetName", wt.LPWSTR),
        ("Comment", wt.LPWSTR),
        ("LastWritten", wt.FILETIME),
        ("CredentialBlobSize", wt.DWORD),
        ("CredentialBlob", ctypes.POINTER(ctypes.c_byte)),
        ("Persist", wt.DWORD),
        ("AttributeCount", wt.DWORD),
        ("Attributes", ctypes.c_void_p),
        ("TargetAlias", wt.LPWSTR),
        ("UserName", wt.LPWSTR),
    ]


advapi = ctypes.WinDLL("advapi32", use_last_error=True)
advapi.CredReadW.restype = wt.BOOL
advapi.CredReadW.argtypes = [wt.LPWSTR, wt.DWORD, wt.DWORD,
                             ctypes.POINTER(ctypes.POINTER(CREDENTIAL))]
advapi.CredFree.argtypes = [ctypes.c_void_p]

CRED_TYPE_GENERIC = 1

for target in ["git:https://github.com", "github.com", "git:https://github.com/"]:
    p = ctypes.POINTER(CREDENTIAL)()
    ok = advapi.CredReadW(target, CRED_TYPE_GENERIC, 0, ctypes.byref(p))
    if not ok:
        print(f"  no credential for {target!r} (err {ctypes.get_last_error()})")
        continue
    cred = p.contents
    blob = ctypes.string_at(cred.CredentialBlob, cred.CredentialBlobSize)
    # git-credential-manager stores the secret as UTF-16LE; naive utf-8 gives
    # "g\x00h\x00..." and GitHub answers 400 to the resulting header
    token = (blob.decode("utf-16-le") if b"\x00" in blob else blob.decode("utf-8"))
    token = token.strip().strip("\x00")
    advapi.CredFree(p)
    print(f"  found {target!r}  user={cred.UserName}  token {len(token)} chars")
    out = os.path.join(os.environ["TEMP"], "gh_cred.txt")
    with open(out, "wb") as fh:
        fh.write(token.encode("utf-8"))
    print(f"  wrote {out}")
    sys.exit(0)

print("NO TOKEN FOUND - the credential store has nothing for github")
sys.exit(1)
