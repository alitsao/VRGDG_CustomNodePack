"""Resume an append-only list of scene passes. Pause on errors or STOP. Never retries an ambiguous job."""
import json, sys, time, subprocess, os
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from plan import check,read

def main(w):
    queue=w/'tasks.txt'
    log=w/'done.jsonl'
    lock=w/'runner.lock'
    with lock.open('x') as f:
        f.write(str(os.getpid()))
    try:
        while not any((w/x).exists() for x in ('STOP','ABORT')):
            tasks=[t.strip() for t in queue.read_text(encoding='utf-8-sig').splitlines() if t.strip()]
            done=[json.loads(line)['task'] for line in log.read_text(encoding='utf8').splitlines()] if log.exists() else []
            check(tasks[:len(done)]==done,'Queue is append-only. Restore original task order.')
            if len(tasks)==len(done):
                print('All listed passes finished. Verify exports separately.')
                return
            task=tasks[len(done)]
            phase,num=task.split()
            check(phase in ('draft','finalize') and num.isdigit(),'Bad task '+task)
            if phase=='finalize':
                approved=w/'approved.txt'
                check(approved.exists() and num in approved.read_text(encoding='utf-8-sig').split(),'Review needed for '+task)
            print(time.ctime(),task,flush=True)
            subprocess.run([sys.executable,'-B',str(here/'ref_builder.py'),str(w),phase,num],check=True)
            with log.open('a',encoding='utf8') as f:
                f.write(json.dumps(dict(task=task,completed=time.time()))+'\n')
    finally:
        lock.unlink(missing_ok=True)
if __name__=='__main__': main(Path(sys.argv[1]).resolve())
