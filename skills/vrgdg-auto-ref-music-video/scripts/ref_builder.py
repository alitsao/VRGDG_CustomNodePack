"""Builder client. setup creates a fresh project. check is read-only. Render one scene/pass per call."""
import sys, json, argparse, time, urllib.request, urllib.parse, hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from plan import build, read, check, LOCK, config
import guide
from minimax.settings_payload import minimax_h3_settings_for_scene
from minimax.scene_inputs import ordered_reference_items
sys.path.insert(0,str(Path(config.SKILLS)/'vrgdg-builder-api'/'scripts'))
import vb

def idle():
    reasons=vb.busy()
    check(not reasons,' / '.join(reasons))

def free():
    idle()
    req=urllib.request.Request(config.COMFY+'/free',data=b'{"unload_models":true,"free_memory":true}',
                               headers={'Content-Type':'application/json'})
    urllib.request.urlopen(req,timeout=90).read()
    time.sleep(3)

def call(method,path,body=None,rev=False):
    status,env=vb.call(method,path,body,vb.project_revision(path) if rev else None)
    check(0<status<400 and env.get('ok'),f'{method} {path}: {str(env.get("error"))[:450]}')
    data=env.get('data') or {}
    if isinstance(data,dict) and data.get('job_id'):
        print('Following job',data['job_id'],flush=True)
        data=vb.wait_job(data['job_id'])['data']
        check(data.get('status')=='succeeded',str(data.get('error') or data.get('status')))
    return data

def save_scene(b,s):
    url=b+f"/scenes/{s['n']}"
    call('PUT',url+'/minimax-references',{'keys':s['keys']},True)
    call('PATCH',url,{'scene_defaults':{'minimax_h3_cut_frequency':s['cut_frequency']},
                      'minimax_h3_prompt':s['prompt']},True)

def setup(b,p,folder):
    check(not folder.exists(),'Choose a new builder_project. Existing folder protected.')
    status,_=vb.call('GET',b+'/summary')
    check(status==404,f'Project lookup returned {status}. Only create a new project.')
    call('POST','/projects',{'name':p['project']})
    call('PATCH',b+'/settings',{'project':{'video_engine':'minimax_h3'},'minimax_h3':p['settings']},True)
    call('PUT',b+'/audio',{'audio_path':p['song']},True)
    text='\n'.join(f"{s['start']:.4f} --> {s['end']:.4f} {' '.join(s['lyrics'].split())}".rstrip() for s in p['scenes'])
    call('POST',b+'/timeline/bulk',{'mode':'ranges','action':'replace','text':text},True)
    rows=call('GET',b+'/scenes')['items']
    check(len(rows)==len(p['scenes']),'Timeline length mismatch')
    for kind in ['subjects','locations']:
        for c in p[kind]:
            item={'name':c['name'],'description':c.get('description',c['name']),
                  'image':{'path':c['image'],'name':Path(c['image']).name}}
            if kind=='subjects': item['reference_type']=c.get('reference_type','character')
            call('PUT',b+'/references/'+kind+'/'+c['id'],item,True)
    mapping={'subjects':{},'locations':{}}
    for row,s in zip(rows,p['scenes']):
        check(int(row['number'])==s['n'],'Scene order changed')
        mapping['subjects'][row['id']]=s['subjects']
        if s['location']: mapping['locations'][row['id']]=s['location']
    call('PUT',b+'/references/scene-mapping',mapping,True)
    for s in p['scenes']: save_scene(b,s)

def verify(session,p,s):
    i=s['n']-1
    check(len(session['segments'])==len(p['scenes']),'Scene count changed')
    seg=session['segments'][i]
    cfg=minimax_h3_settings_for_scene(session,seg)
    for k in [*LOCK,'diffusion_model_name','two_pass_pass1_steps','two_pass_pass2_steps','self_refine_pass1',
              'two_pass_lora_name','two_pass_latent_upscale_scale','two_pass_pass2_denoise','anyflow_pass1','liteca_pass1']:
        check(cfg.get(k)==p['settings'].get(k),f"Scene {i+1} {k}={cfg.get(k)} expected {p['settings'].get(k)}")
    check(all(abs(seg[k]-s[k])<.001 for k in ('start','end')),'Scene timing changed')
    check(seg.get('minimax_h3_prompt','').strip()==s['prompt'].strip() and not seg.get('minimax_h3_pass2_prompt'),'Prompt mismatch')
    items=ordered_reference_items(session,seg,cfg['video_mode'],i)
    check([o['key'] for o in items]==s['keys'],'Picture order differs from plan')
    check([Path(o['image']['path']).resolve() for o in items]==list(map(Path,s['files'])),'Reference paths changed')
    return seg

def verify_graph(g,s):
    node=g['136']
    check(node['class_type']=='MiniMaxH3ReferenceToVideo','Wrong H3 graph')
    check(not any(k in v['inputs'] for v in g.values() for k in ('first_frame','last_frame')),'Keyframe input detected')
    media=g['180']['inputs']
    check(list(map(Path,json.loads(media['image_paths'])))==list(map(Path,s['files'])),'Wrong graph image order')
    check(not json.loads(media['video_references']),'Unexpected reference video')
    for i in range(len(s['files'])):
        check(node['inputs'].get(f'ref_images.ref_image_{i}')==['180',i],'Picture slot mismatch')
    check(g['138']['inputs']['value'].strip()==s['prompt'].strip(),'Actual H3 prompt changed')

def validate_draft(folder,seg,s,cfg,p):
    key=seg['minimax_h3_draft']['id']
    d=folder/'minimax_drafts'/key
    check((d/'pass1.pt').stat().st_size>0,'Missing draft latent')
    workflow=read(d/'workflow.json')
    check(workflow['draft_scene_number']==s['n'] and all(abs(workflow['draft_'+k]-s[k])<.001 for k in ('start','end')),'Wrong draft')
    g=workflow['prompt']
    verify_graph(g,s)
    ex=cfg['expect']
    names=json.dumps(g)
    for token in [ex['model'],ex['pass2_lora'],*ex.get('also',[])]:
        check(token in names,'Wrong graph, missing '+token)
    check(('SamplerSelfRefinePlus' in names)==ex['self_refine'],'Self-Refine mismatch')
    check(g['124']['inputs']['steps']==ex['pass1_steps'] and int(g['190']['inputs']['value'])==p['settings']['two_pass_pass2_steps'],'Steps mismatch')
    check([str(g[i]['inputs']['expression']) for i in ['186','187']]==ex['pass1_size'],'Pass 1 size mismatch')
    return key

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('work',type=Path)
    ap.add_argument('action',choices=['setup','check','sync','draft','finalize'])
    ap.add_argument('scene',type=int,nargs='?')
    a=ap.parse_args()
    w=a.work.resolve()
    p=build(w)
    check(p==read(w/'plan.json'),'Recompile plan before using Builder')
    cfg=config.load(w)
    folder=Path(config.OUT)/p['project']
    b='/projects/'+urllib.parse.quote(p['project'],safe='')
    def session(): return read(folder/'vrgdg_builder_session.json')
    audio=w/'audio'/'locked_guide.wav'
    check(audio.is_file() and guide.fingerprint(w,p)==(w/'audio'/'guide.sha256').read_text(),'Rebuild guide')
    if a.action!='check':
        check(not (w/'ABORT').exists() and not (w/'STOP').exists(),'Project paused')
        idle()
    if a.action=='setup': setup(b,p,folder)
    if a.action in ('setup','check'):
        state=session()
        for s in p['scenes']:
            verify(state,p,s)
            print('OK',s['n'],s['keys'])
        return
    check(a.scene and 1<=a.scene<=len(p['scenes']),'Supply scene number')
    s=p['scenes'][a.scene-1]
    if a.action=='sync':
        seg=session()['segments'][a.scene-1]
        check(all(abs(seg[k]-s[k])<.001 for k in ('start','end')),'Wrong timeline')
        save_scene(b,s)
        verify(session(),p,s)
        return
    seg=verify(session(),p,s)
    receipt=w/f'draft_{a.scene:03}.json'
    with guide.sf.SoundFile(audio) as src:
        start=round(max(s['start']-p['settings']['warmup_frames']/24,0)*src.samplerate)
        src.seek(start)
        sound=src.read(round((s['end']+p['settings']['cooldown_frames']/24)*src.samplerate)-start,dtype='int32')
    stamp=hashlib.sha256(json.dumps([s,p['settings'],hashlib.sha256(sound.tobytes()).hexdigest(),
          [Path(f).stat().st_mtime_ns for f in s['files']]],sort_keys=True).encode()).hexdigest()
    body={'mode':'minimax_h3','render_phase':a.action}
    ff=s['end']-s['start']>8.
    if a.action=='finalize':
        key=validate_draft(folder,seg,s,cfg,p)
        check(read(receipt)==[key,stamp],'Draft inputs changed. Review before pass 2.')
    else:
        body['audio_path']=str(audio)
    call('PATCH',b+'/settings',{'minimax_h3':{'pass1_use_feedforward':ff,'pass2_use_feedforward':ff}},True)
    verify(session(),p,s)
    free()
    try:
        call('POST',b+f'/scenes/{a.scene}/video/render',body)
    finally:
        free()
    seg=verify(session(),p,s)
    if a.action=='draft':
        key=validate_draft(folder,seg,s,cfg,p)
        receipt.write_text(json.dumps([key,stamp]))
        print('Verified draft',key)
    print(a.action,a.scene,seg.get('video_path') or seg.get('rendered_video_path',''))
if __name__=='__main__': main()


