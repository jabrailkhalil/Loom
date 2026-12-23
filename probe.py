import subprocess

aborted=[]
for name,month,day in [("America/Nuuk",3,29),("Africa/Cairo",4,24),("Asia/Beirut",3,29),
                       ("America/Havana",3,8),("America/Santiago",9,6),("Atlantic/Azores",3,29),
                       ("Europe/Berlin",3,29),("America/New_York",11,1)]:
    for mode in ("named","offset"):
        p=subprocess.run(["./probe.exe",mode,name,str(month),str(day)],capture_output=True,timeout=30)
        events=p.stderr.decode("utf8","replace").splitlines()
        last=next((x for x in reversed(events) if x.startswith(("short ","date ","calendar ","complete"))),"setup")
        print(name,mode,hex(p.returncode & 0xFFFFFFFF),last,flush=True)
        if p.returncode:
            if mode!="named" or not last.startswith(("short ","date ")):raise SystemExit(1)
            aborted.append(name)
        elif last!="complete":raise SystemExit(1)
print("Named-zone failures",aborted)
if not aborted:raise SystemExit("No negative control reproduced")
