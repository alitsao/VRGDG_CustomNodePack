"""Make a full-length locked performance guide. Original song stays separate."""
from pathlib import Path
import sys, json, hashlib, math
sys.path.insert(0,str(Path(__file__).resolve().parent))
import plan
import soundfile as sf
import numpy as np
from scipy.signal import resample_poly

def fingerprint(w,p):
    slices=[[s['start'],s['end'],s['times'],s['drives']] for s in p['scenes']]
    used={t for *_,drives in slices for drive in drives for t in drive}
    files=[w/'audio'/'SONG.wav',Path(p['song'])]+[w/'stems'/(t+'.wav') for t in sorted(used-{'mix','silence'})]
    return hashlib.sha256(json.dumps([slices,[(str(f),f.stat().st_size,f.stat().st_mtime_ns) for f in files]]).encode()).hexdigest()

def prepare(w,p):
    sig=fingerprint(w,p)
    sr=48000
    length=sf.info(p['song']).duration
    end=p['scenes'][-1]['end']
    plan.check(sf.info(w/'audio'/'SONG.wav').duration<=end+1/24 and end<=length+.001,'Check song coverage or trailing padding')
    guide=np.zeros((round(length*sr),2),dtype='float32')
    for name in sorted({k for s in p['scenes'] for d in s['drives'] for k in d}-{'silence'}):
        f=w/'audio'/'SONG.wav' if name=='mix' else w/'stems'/(name+'.wav')
        data,rate=sf.read(f,always_2d=True,dtype='float32')
        if rate!=sr:
            g=math.gcd(rate,sr)
            data=resample_poly(data,sr//g,rate//g,axis=0)
        plan.check(abs(len(data)/sr-sf.info(w/'audio'/'SONG.wav').duration)<.15,'Check stem sync '+name)
        for s in p['scenes']:
            marks=[round((s['start']+x)*sr) for x in s['times']]+[round(s['end']*sr)]
            for a,b,d in zip(marks,marks[1:],s['drives']):
                if name in d:
                    b=min(b,len(data))
                    guide[a:b]+=data[a:b]
    guide/=max(1.,float(np.max(np.abs(guide)))/.98)
    sf.write(w/'audio'/'locked_guide.wav',guide,sr,subtype='PCM_24')
    (w/'audio'/'guide.sha256').write_text(sig)
    print('Locked guide ready',len(guide)/sr,'seconds')
if __name__=='__main__':
    w=Path(sys.argv[1]).resolve()
    prepare(w,plan.build(w))
