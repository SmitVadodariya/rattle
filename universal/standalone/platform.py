"""Validate the selected CI output and summarize process counters in MiB."""
from pathlib import Path
import json
import re

def require(ok, label):
    if not ok:
        raise ValueError(label)

def verify(record):
    for os, counts in [('linux',[4,11,22,11,29,1,26]),('windows',[7,11,22,14,1,28,1,26])]:
        rows = record[os]
        totals = [int(m[1]) for row in rows if (m:=re.match(
            r'^test result: ok\. (\d+) passed; 0 failed; 0 ignored;',row))]
        require(totals==counts,os+" counts")
        require(any('Checking antt-refiner' in x for x in rows),os+" refiner")
        require(any('Finished ' in x and 'dev' in x for x in rows),os+" dev build")
        require(not any('FAILED' in x or x.startswith("error:") for x in rows),os+" failure")
    lines=record["windows"]
    require("Session sweep complete" in lines,"final marker")
    series=[x.split('MEM ',1)[1].split() for x in lines if 'MEM ' in x]
    require(len(series)==25 and series[0][:2]==['0','start'],"start")
    base=int(series[0][2])
    require(base>0,"baseline")
    samples=[]
    for kind,counts in [('judge',[1,2,4,8,4,2,1]),('values',[1,2,4,2,1])]:
        for n in counts:
            i=2*len(samples)+1
            live,drop=series[i:i+2]
            require(live[:2]==[str(n),kind] and drop[:2]==[str(n),'drop'],"order")
            for row in [live,drop]:
                commit,rss,peak,peak_rss=map(int,row[2:])
                require(0<commit<=peak and 0<rss<=peak_rss,"counters")
            require(int(drop[2])<int(live[2]) and int(drop[2])<=base+16*2**20,"retention")
            samples.append((kind,n,*[int(x) for x in live[2:4]],int(drop[2])))
    return samples

if __name__=='__main__':
    data=json.loads(Path(__file__).with_name("platform.json").read_text())
    samples=verify(data)
    for label in ["MEM 8 judge","MEM 4 values","MEM 1 drop","Session sweep complete","test result:"]:
        bad={**data,"windows":[s for s in data["windows"] if label not in s]}
        try:
            verify(bad)
        except ValueError:
            continue
        raise ValueError("undetected "+label)
    print("kind sessions private_MiB working_MiB post_drop_private_MiB")
    for kind,n,*vals in samples:
        print(kind,n,*[round(x/2**20,2) for x in vals])
    print("12 cycles verified and 5 missing-evidence controls rejected")
