"""Compile the storyboard locally. No GPU or API calls."""
import argparse, json, os, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import config, presets
pack_dir = os.environ.get("VRGDG_NODE_PACK")
if not pack_dir:
    raise SystemExit("Set VRGDG_NODE_PACK to the installed Video Builder node pack directory.")
PACK = Path(pack_dir).resolve()
sys.path.insert(0,str(PACK))
from minimax.prompt_assembly import storyboard_cut_plan_for_duration, validate_minimax_h3_prompt
from minimax.shot_prompt import assemble_prompt

LOCK = dict(video_mode='reference_to_video', audio_mode='input_audio', render_pass='two_pass',
            continuity_mode='off', pipeline='standard', continuity_prompt_from_last_frame=False)
TAG = re.compile(r'\{([A-Za-z0-9_-]+)\}')
BAD = re.compile(r'\b(?:start(?:ing)?|first|initial|last|end|key)[ _-]?(?:frame|image)\b|(?:begin|open|start|continue|animate|match|recreate)\w* (?:exactly )?(?:on |from |with )?(?:the )?(?:image|picture|reference|\{)|image[ _+-]+(?:reference[ _+-]+)?to[ _-]video|<Picture|<Audio|\[Shot|<d>|negative prompt|\b(?:no|not|without|never|nothing|cannot|none|avoid|exclude|jaw|open.mouthed)\b|n[\x27\u2019]t\b|mouth (?:opens|open)',re.I)
def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def check(ok,msg):
    if not ok: raise ValueError(msg)
def namecheck(x):
    check(isinstance(x,str) and re.fullmatch(r'[A-Za-z0-9_-]+',x),f'Invalid id {x}')
def valid_prose(t):
    hit=BAD.search(t)
    check(t.strip() and not hit,f'Rewrite visual direction: {hit.group() if hit else "empty"} in {t}')
def settings(cfg):
    opts={**read(HERE/'base_h3_settings.json'), **presets.get(cfg['preset'])[1]['settings']}
    for k,v in cfg.get('h3_overrides',{}).items():
        check(k in opts and (k not in LOCK or v==LOCK[k]),f'Unsupported setting {k}={v}')
        opts[k]=v
    return {**opts,**LOCK}
def build(w,timing=False):
    cfg=config.load(w)
    story=read(w/'storyboard.json')
    project=cfg['builder_project']
    check(project.strip(' .')==project and project and not re.search(r'[\\/:*?"<>|]',project),'Invalid project name')
    p=dict(project=project,settings=settings(cfg),song=str(w/'audio'/'render_audio.wav'),scenes=[],subjects=[],locations=[])
    cards={}
    for k in ('subjects','locations'):
        for item in story.get(k,[]):
            ident=item['id']
            namecheck(ident)
            check(ident not in cards,'Duplicate id '+ident)
            path=(w/item['image']).resolve()
            if not timing: check(path.is_file(),f'Missing {path}')
            card=dict(item,image=str(path))
            p[k].append(card)
            cards[ident]=(k[:-1]+':'+ident,card)
    prev=0
    for n,src in enumerate(story['scenes'],1):
        label=f'Scene {n}: '
        check(not (set(src)-{'end','refs','shots','lyrics'}),label+'unexpected scene fields')
        end=round(float(src['end'])*24)
        check(24<=end-prev<=288,label+'duration outside 1–12 s')
        s=dict(n=n,start=prev/24,end=end/24,lyrics=src.get('lyrics',''))
        dur=(end-prev)/24
        prev=end
        p['scenes'].append(s)
        if timing: continue
        ids=src['refs']
        check(1<=len(ids)<=5 and len(set(ids))==len(ids),label+'use 1–5 distinct refs')
        keys,files,people=[],[],[]
        for i in ids:
            key,c=cards[i]
            keys.append(key)
            files.append(c['image'])
            if key.startswith('subject:'):
                members=c.get('members',[i])
                check(isinstance(members,list) and members,label+'list lineup members')
                people.extend(members)
        check(len(set(people))==len(people) and len(set(files))==len(files),label+'duplicate identity or file')
        loc=[i for i in ids if cards[i][0].startswith('location:')]
        check(len(loc)<=1,label+'one setting per scene')
        subjects=[i for i in ids if i not in loc]
        shots=src['shots']
        times=[round(float(q['at'])*24)/24 for q in shots]
        check(times and times[0]==0 and all(y-x>=.99999 for x,y in zip(times,times[1:]+[dur])),label+'check cuts and tail for subsecond shots')
        cuts=next((v for f in range(11) if (v:=storyboard_cut_plan_for_duration(dur,f))['shot_count']==len(shots)),None)
        check(cuts,label+'unsupported shot count')
        cuts['cut_times_seconds']=times[1:]
        used=set()
        descriptions=[]
        audio=[]
        last=0
        for q,x,y in zip(shots,times,times[1:]+[dur]):
            check(not (set(q)-{'at','text','drive','sing'}),label+'unexpected shot fields')
            text=q['text']
            valid_prose(text)
            visible=set(TAG.findall(text))
            check(visible<=set(ids),label+f'unknown refs {visible-set(ids)}')
            used.update(visible)
            tag=lambda i:f'<Picture {ids.index(i)+1}>'
            text=TAG.sub(lambda m:tag(m[1]),text)
            check('{' not in text and '}' not in text,label+'malformed reference')
            drive=q['drive']
            check(isinstance(drive,list) and drive and len(set(drive))==len(drive) and
                  (set(drive)<={'vocals','drums','bass','other'} or drive in (['mix'],['silence'])),label+'bad drive')
            audio.append(drive)
            cues=q.get('sing',[])
            check(bool(cues)==bool({'vocals','mix'}&set(drive)),label+'match visible singing cues to vocal drive')
            for cue in cues:
                who=cue['id']
                check(who in visible and who in subjects,label+'bind visible singer')
                words=read(w/'scene_align'/f's{n:02}.json')['words']
                a,b=cue['words']
                check(last<a<=b<=len(words),label+'invalid lyric word range')
                last=b
                u,v=float(words[a-1]['start']),float(words[b-1]['end'])
                check(x-.05<=u<v<=y+.05,label+f'lyric crosses cut {x}–{y}')
                line=' '.join(word['text'] for word in words[a-1:b])
                check(not re.search('[<>]',line),label+'invalid lyric markup')
                mood=cue['emotion']
                valid_prose(mood)
                text+=f" {cards[who][1]['name']} from {tag(who)} sings in sync with <Audio 1> from {u:.2f} s to {v:.2f} s, <d>[{cfg.get('language','English')}, {mood}, singing] {line}</d>."
            descriptions.append(text)
        check(used==set(ids),label+f'unused refs {set(ids)-used}')
        style=cfg.get('visual_style','photorealistic cinematic')
        valid_prose(style)
        prompt=assemble_prompt(descriptions,cuts,style)
        check(set(re.findall(r'<Picture (\d+)>',prompt))==set(map(str,range(1,len(ids)+1))),label+'picture tags')
        result=validate_minimax_h3_prompt(prompt,mode=LOCK['video_mode'],fail_on_invalid_prompt_formats=True)
        check(result['valid'],str(result['errors']))
        s.update(subjects=subjects,location=next(iter(loc),None),keys=keys,files=files,cut_frequency=cuts['frequency'],
                 times=times,drives=audio,prompt=prompt)
    check(p['scenes'],'Empty storyboard')
    p['timing_only']=timing
    return p

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('work',type=Path)
    parser.add_argument('--timing-only',action='store_true')
    args=parser.parse_args()
    w=args.work.resolve()
    p=build(w,args.timing_only)
    (w/'prompts').mkdir(exist_ok=True)
    if not args.timing_only:
        for s in p['scenes']:
            (w/'prompts'/f"video_s{s['n']:02}.txt").write_text(s['prompt'],encoding='utf8')
            print(s['n'],s['keys'],s['times'],s['drives'])
    (w/'plan.json').write_text(json.dumps(p,indent=2,ensure_ascii=False),encoding='utf8')
    print(len(p['scenes']),'scenes',p['settings']['video_mode'],'timing only' if args.timing_only else 'compiled')


