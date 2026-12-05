"""Administrative helper only; does not execute generated commands."""
from pathlib import Path
import shutil
import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

BASE = Path(__file__).resolve().parent
FOLDERS = ('01_Hunchly','02_Screen_Recording','03_Network_Capture','04_HTTP_Archive','05_Native_Files','06_Acquisition_Logs','07_Integrity_Verification')
TEMPLATE = BASE / 'templates' / 'Acquisition_Session_Record.xlsx'

def initialize(parent, name):
    if not name or name in ('.','..') or any(c in name for c in '<>:"/\\|?*') or name.endswith(('.', ' ')):
        raise ValueError('Enter a valid single Windows folder name.')
    if not TEMPLATE.is_file():
        raise FileNotFoundError(TEMPLATE)
    root = Path(parent) / name
    root.mkdir(exist_ok=False)
    for folder in FOLDERS:
        (root / folder).mkdir()
    shutil.copyfile(TEMPLATE, root / FOLDERS[5] / TEMPLATE.name)
    return root

def quote(s):
    return "'" + str(s).replace("'", "''") + "'"

def commands(root):
    root = str(root)
    start = f"$ErrorActionPreference = 'Stop'\nSet-Location -LiteralPath {quote(root)}\n"
    integrity = start + "Set-Location -LiteralPath '07_Integrity_Verification'\n"
    def native(body):
        return '& {\n' + integrity + body + '\n}'
    clock = r'''& {
    Get-Date -Format o
    [DateTime]::UtcNow.ToString('o')
    Get-TimeZone
    w32tm /query /status /verbose
    w32tm /query /source
    w32tm /stripchart /computer:time.nist.gov /dataonly /samples:5
} 2>&1 | Out-File -LiteralPath $out -Encoding utf8 -NoClobber'''
    def clock_cmd(label):
        return '& {\n'+start+f"$out = '06_Acquisition_Logs\\Clock_Sync_{label}.txt'\n"+clock+'\n}'
    hashing = r'''$root = (Get-Location).Path
$folders = @('01_Hunchly','02_Screen_Recording','03_Network_Capture','04_HTTP_Archive','05_Native_Files','06_Acquisition_Logs')
$out = '07_Integrity_Verification\SHA256_Manifest.csv'
if (Test-Path -LiteralPath $out) { throw 'Manifest already exists.' }
$files = @(Get-ChildItem -LiteralPath $folders -Recurse -File -Force | Where-Object { $_.FullName -ne (Join-Path $root '06_Acquisition_Logs\Acquisition_Session_Record.xlsx') -and $_.Name -notlike '~$*' } | Sort-Object FullName)
if (!$files.Count) { throw 'No evidence files found.' }
$rows = foreach ($f in $files) {
    [PSCustomObject]@{RelativePath=$f.FullName.Substring($root.Length+1); SizeBytes=$f.Length; SHA256=(Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash}
}
$rows | Export-Csv -LiteralPath $out -NoTypeInformation -Encoding UTF8 -NoClobber
Write-Host "Manifest created: $($files.Count) files"'''
    verify = r'''$root = (Get-Location).Path
$manifest = Import-Csv -LiteralPath '07_Integrity_Verification\SHA256_Manifest.csv'
if (!$manifest) { throw 'Empty manifest.' }
$results = foreach ($r in $manifest) {
    $p = Join-Path $root $r.RelativePath
    $ok = (Test-Path -LiteralPath $p -PathType Leaf)
    if ($ok) { $ok = ((Get-Item -LiteralPath $p).Length -eq [long]$r.SizeBytes) -and ((Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash -eq $r.SHA256) }
    [PSCustomObject]@{RelativePath=$r.RelativePath; Match=$ok}
}
$results | Format-Table -AutoSize
if ($results | Where-Object { !$_.Match }) { throw 'Verification FAILED' }
Write-Host 'All listed files match. Check separately for unexpected files.' '''
    return {
        '01 Clock log — start':clock_cmd('Start'),
        '02 Clock log — end':clock_cmd('End'),
        '03 Generate manifest':'& {\n'+start+hashing+'\n}',
        '04 Generate timestamp request':native("if (Test-Path 'Timestamp_Request.tsq') { throw 'Request exists.' }\nopenssl ts -query -data SHA256_Manifest.csv -sha256 -cert -out Timestamp_Request.tsq\nif ($LASTEXITCODE -ne 0) { throw 'OpenSSL failed.' }"),
        '05 Submit to FreeTSA':native("if (Test-Path 'Timestamp_Response.tsr') { throw 'Response exists.' }\ncurl.exe --fail --show-error -H 'Content-Type: application/timestamp-query' --data-binary '@Timestamp_Request.tsq' https://freetsa.org/tsr -o Timestamp_Response.tsr\nif ($LASTEXITCODE -ne 0) { throw 'Submission failed; inspect any partial output.' }"),
        '06 Inspect and verify timestamp':native(r'''if (Test-Path 'Verification_Log.txt') { throw 'Verification log exists.' }
& {
    openssl ts -reply -in Timestamp_Response.tsr -text
    if ($LASTEXITCODE -ne 0) { throw 'Response inspection failed.' }
    openssl ts -verify -data SHA256_Manifest.csv -in Timestamp_Response.tsr -CAfile cacert.pem -untrusted tsa.crt
    if ($LASTEXITCODE -ne 0) { throw 'Manifest verification failed.' }
    openssl ts -verify -queryfile Timestamp_Request.tsq -in Timestamp_Response.tsr -CAfile cacert.pem -untrusted tsa.crt
    if ($LASTEXITCODE -ne 0) { throw 'Request verification failed.' }
    'Both verification checks passed.'
} 2>&1 | Tee-Object -FilePath Verification_Log.txt'''),
        '07 Verify listed evidence hashes (source or destination)':'& {\n'+start+verify+'\n}',
    }

def main():
    app=tk.Tk(); app.title('Digital Preservation Utilities'); app.geometry('1000x720')
    tabs=ttk.Notebook(app); tabs.pack(fill='both',expand=True,padx=14,pady=14)
    init=ttk.Frame(tabs,padding=20); cmd=ttk.Frame(tabs,padding=20)
    tabs.add(init,text='Initialize session'); tabs.add(cmd,text='Integrity commands')
    parent=tk.StringVar(); name=tk.StringVar(value='ACQ_001_Facebook'); session=tk.StringVar()
    def browse(var):
        p=filedialog.askdirectory();
        if p: var.set(p)
    def pathrow(frame,label,var,row):
        ttk.Label(frame,text=label).grid(row=row,column=0,sticky='w',pady=8)
        ttk.Entry(frame,textvariable=var,width=75).grid(row=row,column=1,sticky='ew',padx=8)
        ttk.Button(frame,text='Browse',command=lambda:browse(var)).grid(row=row,column=2)
        frame.columnconfigure(1,weight=1)
    pathrow(init,'Parent folder',parent,0)
    ttk.Label(init,text='Session folder name').grid(row=1,column=0,sticky='w')
    ttk.Entry(init,textvariable=name).grid(row=1,column=1,sticky='ew',padx=8)
    def create():
        try:
            if not parent.get() or not Path(parent.get()).is_dir(): raise ValueError('Select an existing parent folder.')
            p=initialize(parent.get(),name.get().strip()); session.set(str(p)); messagebox.showinfo('Created',str(p)); tabs.select(cmd)
            if os.name=='nt': os.startfile(p)
        except Exception as e: messagebox.showerror('Cannot create session',str(e))
    ttk.Button(init,text='Create session',command=create).grid(row=2,column=1,sticky='w',pady=15)
    ttk.Label(init,text='Creates seven folders and copies the blank Excel template. Never overwrites an existing session.').grid(row=3,column=0,columnspan=3,sticky='w')
    pathrow(cmd,'Session folder',session,0)
    options=list(commands('example')); choice=tk.StringVar(value=options[0]); combo=ttk.Combobox(cmd,textvariable=choice,values=options,state='readonly',width=70); combo.grid(row=1,column=0,columnspan=3,sticky='ew',pady=8)
    output=tk.Text(cmd,wrap='none',font=('Consolas',10)); output.grid(row=3,column=0,columnspan=3,sticky='nsew'); cmd.rowconfigure(3,weight=1)
    def refresh(*_):
        output.delete('1.0','end')
        if session.get(): output.insert('1.0',commands(session.get())[choice.get()])
    def copy():
        if not session.get(): return messagebox.showwarning('Select folder','Select a session folder first.')
        app.clipboard_clear(); app.clipboard_append(commands(session.get())[choice.get()]); app.update()
    ttk.Button(cmd,text='Copy command',command=copy).grid(row=2,column=0,sticky='w',pady=8)
    ttk.Label(cmd,text='Review and run manually in PowerShell. Stop on errors.').grid(row=2,column=1,sticky='w')
    session.trace_add('write',refresh); choice.trace_add('write',refresh)
    app.mainloop()

if __name__=='__main__': main()
