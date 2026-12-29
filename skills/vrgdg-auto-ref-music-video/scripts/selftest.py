"""Offline reference-only regression test. No network or GPU."""
import sys, tempfile, json, copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import plan, ref_builder as builder, guide
from minimax.scene_inputs import resolve_scene_inputs
from minimax.settings_payload import build_minimax_render_payload

def rejects(func,*args):
    try: func(*args)
    except ValueError: return
    raise AssertionError('Accepted bad input')
def test(w):
    def write(name,data): (w/name).write_text(json.dumps(data),encoding='utf8')
    for f in ('refs','scene_align','audio','stems'): (w/f).mkdir()
    story=plan.read(plan.HERE.parent/'references'/'storyboard.json')
    write('storyboard.json',story)
    write('scene_align/s01.json',{'words':[dict(text=t,start=i*.6+.2,end=i*.6+.7) for i,t in enumerate('Let it ring'.split())]})
    for item in story['subjects']+story['locations']: (w/item['image']).touch()
    for preset in plan.presets.PRESETS:
        write('project.json',dict(title='Offline sample',preset=preset))
        p=plan.build(w)
        refs={k:[dict(c,image={'path':c['image']}) for c in p[k]] for k in ['subjects','locations']}
        session={'minimax_h3_settings':p['settings'],'flux_reference_builder':refs,'segments':[
            dict(id=str(s['n']),start=s['start'],end=s['end'],minimax_h3_prompt=s['prompt'],
                 minimax_h3_reference_keys=s['keys'],approved_image_path='decoy.png') for s in p['scenes']]}
        for i,s in enumerate(p['scenes']):
            seg=builder.verify(session,p,s)
            payload=build_minimax_render_payload(builder.minimax_h3_settings_for_scene(session,seg))
            assert payload['video_mode']=='reference_to_video'
            inputs=resolve_scene_inputs(session,seg,payload['video_mode'],i,continuity_mode='off',
                    previous_segment=None,project_folder=str(w),scene_number=i+1,extract_final_frame=None,render_pass='two_pass')
            assert inputs['image_paths']==s['files'] and not inputs['missing_image_paths']
            g=plan.read(plan.PACK/'Workflows'/'UsedForUIDoNotTouch'/'minimax_audio_driven_builder_latent_upscale_2pass_api.json')
            g['180']['inputs'].update(image_paths=json.dumps(inputs['image_paths']),video_references='[]')
            g['138']['inputs']['value']=s['prompt']
            builder.verify_graph(g,s)
            g['136']['inputs']['first_frame']=['180',0]
            rejects(builder.verify_graph,g,s)
        assert 'Iris from <Picture 1>' in p['scenes'][0]['prompt']
        assert 'rail of <Picture 1>' in p['scenes'][1]['prompt']
        print('PASS',preset,'reference order, native assembler, settings, two-pass template')
    print(p['scenes'][0]['prompt'])
    for name,duration,level in [('audio/SONG',14,.35),('audio/render_audio',17,.35),('stems/drums',14,.1),
                                ('stems/vocals',14,.2),('stems/other',14,.05)]:
        guide.sf.write(w/(name+'.wav'),guide.np.full(duration*24000,level),24000)
    guide.prepare(w,p)
    x,sr=guide.sf.read(w/'audio'/'locked_guide.wav')
    assert guide.np.allclose(x[[sr,4*sr,10*sr,15*sr],0],[.3,.1,.05,0],atol=.001)
    for mode in ('image_to_video','image_reference_to_video','text_to_video'):
        rejects(plan.settings,dict(preset='SR 25/8',h3_overrides={'video_mode':mode}))
    for text in ('The shot begins exactly from <Picture 1>.','Open on the start frame.','Continue from {lead}.','No camera motion.'):
        rejects(plan.valid_prose,text)
    for n in range(5):
        bad=copy.deepcopy(story)
        s=bad['scenes'][0]
        if n==0: s['shots'][1]['at']=.5
        if n==1: s['refs']+=['crew']
        if n==2: bad['subjects'][1]['members']=['lead']
        if n==3: s['refs']=['lead','kit','hall','crew','five','six']
        if n==4: s['shots'][0]['drive']=['drums']
        write('storyboard.json',bad)
        rejects(plan.build,w)
    print('PASS audio routing, mode locks, frame wording, flash cuts, unused refs, duplicate identities, cap, singing checks')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d: test(Path(d))

