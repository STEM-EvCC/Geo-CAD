"""Builds the faculty pages (progress.html also gets course-map.json and progress-sample.json): inlines faculty.css, the sample data and the screenshots into each template.
Run: python3 build.py   (writes ../*.html)"""
import json, sys, os, base64
W=os.path.dirname(os.path.abspath(__file__))
OUT=sys.argv[1] if len(sys.argv)>1 else os.path.dirname(W)
css=open(f'{W}/faculty.css',encoding='utf-8').read()
smp=json.load(open(f'{W}/sample.json'))
def build(tpl, out, extra={}):
    s=open(f'{W}/{tpl}',encoding='utf-8').read().replace('{{CSS}}',css)
    for k,v in extra.items(): s=s.replace('{{'+k+'}}',v)
    assert '{{' not in s, (tpl, s[s.find('{{'):s.find('{{')+40])
    open(f'{OUT}/{out}','w',encoding='utf-8').write(s); print(out, len(s))
def esc_script(t): return t.replace('</','<\\/')
build('grades.template.html','grades.html',{'SAMPLE_GB':esc_script(smp['gradebook'].lstrip('﻿')),'SAMPLE_LMG':esc_script(smp['lmg'])})
# Class progress: the built-in course map and the made-up class (only what the page loads, not the worked answers)
cmap=json.load(open(f'{W}/course-map.json',encoding='utf-8'))
ps=json.load(open(f'{W}/progress-sample.json',encoding='utf-8'))
js=lambda o: json.dumps(o,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
build('progress.template.html','progress.html',{'MAP':js(cmap),'SAMPLE':js({'asof':ps['asof'],'files':ps['files']})})
for tpl,out in [('index.template.html','index.html'),('canvas.template.html','canvas-check.html'),('proofs.template.html','proof-editor.html'),('practicals.template.html','practicals.html')]:
    if os.path.exists(f'{W}/{tpl}'):
        extra={}
        if os.path.exists(f'{W}/{tpl}.json'): extra=json.load(open(f'{W}/{tpl}.json'))
        build(tpl,out,extra)
