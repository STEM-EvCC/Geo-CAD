import os
# A small made-up Canvas course export (.imscc) with the kinds of problems the checker looks for.
import zipfile, io, base64, json
NS='xmlns="http://canvas.instructure.com/xsd/cccv1p0"'
def xml(body): return '<?xml version="1.0" encoding="UTF-8"?>\n'+body
groups=[('g1','Weekly Deliverables',40),('g2','Portfolio Checkpoints',50),('g3','Practice (WAMAP)',0)]
rubrics=[('r1','TS 82 weekly deliverable',12),('r2','Unit 1 Checkpoint - outcomes',12)]
A=[ # id, title, state, due, group, points, rubric
 ('a01','Introduce Yourself','published','2026-09-27T23:59:00-07:00','g1',5,None),
 ('a02','Week 1 Upload - Tea Light Lantern','published','2026-09-30T23:59:00-07:00','g1',12,'r1'),
 ('a03','Week 1 Upload - Tea Light Lantern','published','','g1',12,'r1'),
 ('a04','Week 2 Upload - Construction Sheet','published','','g1',12,'r1'),
 ('a05','Week 3 Upload - Construction Plate','published','2026-10-14T23:59:00-07:00','g1',12,'r1'),
 ('a06','Week 4 Upload - Star Compass','unpublished','2026-10-21T23:59:00-07:00','g1',12,'r1'),
 ('a07','Unit 1 Checkpoint - Layout','published','2026-11-11T23:59:00-08:00','g2',16,'r2'),
 ('a08','Final Portfolio','unpublished','','g2',40,None),
 ('a09','WAMAP Practice - Quarter Record','published','2026-12-09T23:59:00-08:00','g3',20,None),
]
DESC={'a04':'<p>Upload a photo of your GeoGebra construction and the sheet.</p>','a08':'<p>Assemble everything. It isn\'t too late until Friday.</p>','a05':'<p>See <a href="$WIKI_REFERENCE$/pages/week-3-reading">the Week 3 reading</a> and <a href="$IMS-CC-FILEBASE$/ts82/week3-plate.pdf">the plate handout</a>.</p>'}
P=[ # id, slug, title, state, html
 ('p01','start-here','Start Here - How This Course Works','active','<p>Your toolkit: GeoGebra, AutoCAD and Tinkercad.</p><p>Each week, read the page, then try the <a href="$WIKI_REFERENCE$/pages/week-8-wamap-practice-guide">WAMAP guide</a>.</p>'),
 ('p02','week-1-reading','Week 1 - Precision, Estimation, and the Shop','active','<p>Read this, then <a href="$CANVAS_OBJECT_REFERENCE$/assignments/a02">upload</a>. <a href="$IMS-CC-FILEBASE$/ts82/lantern.pdf">Lantern handout</a>.</p>'),
 ('p03','week-3-reading','Week 3 - Kerf and the Plate','active','<p>Measure your kerf. <a href="$WIKI_REFERENCE$/pages/kerf-cheat-sheet">Cheat sheet</a>.</p>'),
 ('p04','week-6-reading','Week 6 - Catch-up Friday','unpublished','<p>Finish the paver.</p>'),
 ('p05','week-8-wamap-practice-guide','Week 8 - WAMAP Practice Guide','unpublished','<p>Proofs practice.</p>'),
 ('p06','week-1-reading-3','Week 1 - Precision, Estimation, and the Shop','active','<p>Old copy.</p>'),
 ('p07','coming-soon','Coming Soon!','active','<p>More soon.</p>'),
]
M=[ # id, title, state, items (type, ref, title, state)
 ('m1','Start Here','active',[('WikiPage','p01',None,'active'),('Assignment','a01',None,'active')]),
 ('m2','Week 1 - Precision, Estimation, and the Shop','active',[('WikiPage','p02',None,'active'),('Assignment','a03',None,'active')]),
 ('m3','Week 2 - Constructions','active',[('Assignment','a04',None,'active'),('ExternalUrl',None,'TS 82 CAD','active')]),
 ('m4','Week 3 - Cut the Plate','active',[('WikiPage','p03',None,'active'),('Assignment','a05',None,'active'),('Attachment','f2','ts82-cad (1).html','active')]),
 ('m5','Week 8 - First Proofs','active',[]),
 ('m6','Week 10 - Open Lab Build','unpublished',[('Assignment','a09',None,'active')]),
 ('m7','Portfolio','active',[('Assignment','a07',None,'active'),('Assignment','a08',None,'unpublished')]),
]
F=[('f1','ts82/lantern.pdf',b'%PDF-1.4 sample'),('f2','ts82/ts82-cad (1).html',b'<html></html>')]
z=io.BytesIO(); zf=zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED)
titles={**{a[0]:a[1] for a in A},**{p[0]:p[2] for p in P}}
res=[]
org=[]
for mid,mt,ms,items in M:
    its=''.join(f'<item identifier="{mid}i{k}"' + (f' identifierref="{ref}"' if ref else '') + f'><title>{t or titles.get(ref,"")}</title></item>' for k,(ty,ref,t,st) in enumerate(items))
    org.append(f'<item identifier="{mid}"><title>{mt}</title>{its}</item>')
for a in A: res.append(f'<resource identifier="{a[0]}" type="associatedcontent/imscc_xmlv1p1/learning-application-resource" href="{a[0]}/desc.html"><file href="{a[0]}/desc.html"/><file href="{a[0]}/assignment_settings.xml"/></resource>')
for p in P: res.append(f'<resource identifier="{p[0]}" type="webcontent" href="wiki_content/{p[1]}.html"><file href="wiki_content/{p[1]}.html"/></resource>')
for f in F: res.append(f'<resource identifier="{f[0]}" type="webcontent" href="web_resources/{f[1]}"><file href="web_resources/{f[1]}"/></resource>')
zf.writestr('imsmanifest.xml', xml(f'<manifest identifier="sample" xmlns="http://www.imsglobal.org/xsd/imsccv1p1/imscp_v1p1"><metadata><schema>IMS Common Cartridge</schema></metadata><organizations><organization identifier="org_1"><item identifier="LearningModules">{"".join(org)}</item></organization></organizations><resources>{"".join(res)}</resources></manifest>'))
zf.writestr('course_settings/course_settings.xml', xml(f'<course identifier="c1" {NS}><title>TS 82 Sample (made up)</title><course_code>TS 82</course_code><grading_standard_enabled>true</grading_standard_enabled><grading_standard_identifier_ref>gs1</grading_standard_identifier_ref><group_weighting_scheme>percent</group_weighting_scheme></course>'))
zf.writestr('course_settings/assignment_groups.xml', xml(f'<assignmentGroups {NS}>'+''.join(f'<assignmentGroup identifier="{g}"><title>{t}</title><position>{i+1}</position><group_weight>{w}.0</group_weight></assignmentGroup>' for i,(g,t,w) in enumerate(groups))+'</assignmentGroups>'))
zf.writestr('course_settings/grading_standards.xml', xml(f'<gradingStandards {NS}><gradingStandard identifier="gs1" version="2"><title>EvCC letter grades</title><data>[["A", 0.93], ["A-", 0.9], ["B+", 0.87], ["B", 0.83], ["B-", 0.8], ["C+", 0.77], ["C", 0.73], ["C-", 0.7], ["D+", 0.67], ["D", 0.6], ["F", 0.0]]</data></gradingStandard></gradingStandards>'))
zf.writestr('course_settings/late_policy.xml', xml(f'<late_policy {NS}><missing_submission_deduction_enabled>true</missing_submission_deduction_enabled><missing_submission_deduction>100.0</missing_submission_deduction><late_submission_deduction_enabled>false</late_submission_deduction_enabled></late_policy>'))
zf.writestr('course_settings/rubrics.xml', xml(f'<rubrics {NS}>'+''.join(f'<rubric identifier="{r}"><title>{t}</title><points_possible>{p}.0</points_possible><criteria></criteria></rubric>' for r,t,p in rubrics)+'</rubrics>'))
mm=''
for i,(mid,mt,ms,items) in enumerate(M):
    its=''.join(f'<item identifier="{mid}i{k}"><content_type>{ty}</content_type><workflow_state>{st}</workflow_state><title>{t or titles.get(ref,"")}</title><position>{k+1}</position>'+(f'<identifierref>{ref}</identifierref>' if ref else '')+('<url>https://stem-evcc.github.io/Geo-CAD/</url>' if ty=='ExternalUrl' else '')+'</item>' for k,(ty,ref,t,st) in enumerate(items))
    mm+=f'<module identifier="{mid}"><title>{mt}</title><workflow_state>{ms}</workflow_state><position>{i+1}</position><items>{its}</items></module>'
zf.writestr('course_settings/module_meta.xml', xml(f'<modules {NS}>{mm}</modules>'))
zf.writestr('course_settings/canvas_export.txt','Q: What did the panda say when he was forced out of his natural habitat?\nA: This is un-BEAR-able\n')
for a in A:
    aid,t,st,due,g,pts,rub=a
    zf.writestr(f'{aid}/assignment_settings.xml', xml(f'<assignment identifier="{aid}" {NS}><title>{t}</title><workflow_state>{st}</workflow_state>'+(f'<due_at>{due}</due_at>' if due else '')+f'<points_possible>{pts}.0</points_possible><grading_type>points</grading_type><submission_types>online_upload</submission_types><assignment_group_identifierref>{g}</assignment_group_identifierref>'+(f'<rubric_identifierref>{rub}</rubric_identifierref><rubric_use_for_grading>true</rubric_use_for_grading>' if rub else '')+'<omit_from_final_grade>false</omit_from_final_grade></assignment>'))
    zf.writestr(f'{aid}/desc.html', f'<html><head><title>Assignment: {t}</title></head><body>{DESC.get(aid,"<p>Upload your work.</p>")}</body></html>')
for p in P:
    pid,slug,t,st,h=p
    zf.writestr(f'wiki_content/{slug}.html', f'<html>\n<head>\n<meta http-equiv="Content-Type" content="text/html; charset=utf-8"/>\n<title>{t}</title>\n<meta name="identifier" content="{pid}"/>\n<meta name="editing_roles" content="teachers"/>\n<meta name="workflow_state" content="{st}"/>\n</head>\n<body>\n{h}\n</body>\n</html>')
for f in F: zf.writestr(f'web_resources/{f[1]}', f[2])
zf.close()
data=z.getvalue()
open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'sample-course-export.imscc'),'wb').write(data)
json.dump({'SAMPLE_CC': base64.b64encode(data).decode()}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'canvas.template.html.json'),'w'))
print(len(data),'bytes')
