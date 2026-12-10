"""Build data/second_reading.json: the five blind readings (data/second_reading_answers*.json, keys in
data/second_reading_key*.json) scored against the current extraction (data/derogations.json)."""
import json
import pathlib
L=str(pathlib.Path(__file__).resolve().parent.parent)
d=json.load(open(L+'/data/derogations.json'))
cur={e['id']:e for e in d['untc_entries']}; cur.update({e['cn']:e for e in d['cn_notices']})
lab={e['id']:(e['state'],e['date']) for e in d['untc_entries']}; lab.update({e['cn']:(e['state_header'],e['date']) for e in d['cn_notices']})
ND={6,7,11,15,16,18}
listed=lambda a,p: a in ND or (a==8 and p in (0,1,2,None))
READ=[(1,'second_reading_key.json','second_reading_answers1.json',
       "75 notices: every notice the first extraction flagged + 40 at random. Used to correct the rules on 10 December 2026 (M1)."),
      (2,'second_reading_key2.json','second_reading_answers2.json',
       "40 notices at random. Held out in M1 (recall 0.747), then used to correct the rules in M1b."),
      (3,'second_reading_key3.json','second_reading_answers3.json',
       "60 notices at random (30 UNTC, 30 C.N.) not in readings 1-2. Held out in M1b (precision 1.000, recall 0.870), then used to correct the rules."),
      (4,'second_reading_key4.json','second_reading_answers4.json',
       "60 notices at random (30 UNTC, 30 C.N.) not in readings 1-3. Held out for rules v1 (recall 0.977 on 10 December "
       "2026). Rules v2 (10 December 2026, after Neon's red-team M1-RT-02) were written after it was scored, so against "
       "the current extraction it is no longer held out."),
      (5,'second_reading_key5.json','second_reading_answers5.json',
       "60 notices at random (30 UNTC, 30 C.N.) not in readings 1-4, drawn after rules v2 were frozen (extractor "
       "sha256 e46edab4...). Held out for rules v2 (recall 0.982). Rules v3 (after the human verdicts, 10 December 2026) "
       "were written after it, so it is no longer held out; its score did not change.")]
out={"method":"Blind second readings by Claude Sonnet subagents (10 December 2026), from the notice texts only, "
       "without the extraction. Scores count articles (article level); 'extraction' is the current extraction.",
     "readings":[]}
answers={}
for n,kf,af,desc in READ:
    key=json.load(open(f'{L}/data/{kf}')); ans={a['item']:a for a in json.load(open(f'{L}/data/{af}'))}
    items=[]; tp=fp=fn=0; ptp=pfp=pfn=0
    for item,k in key.items():
        e=cur[k['id']]; ours={(a,p or 0) for a,p in e['provisions']}
        r=ans[item]; answers[k['id']]=r
        theirs={(x['article'],x['paragraph'] or 0) for x in r['derogated_from']+r['named_not_derogated'] if x['article']!=4}
        oa={a for a,_ in ours}; ta={a for a,_ in theirs}
        tp+=len(oa&ta); fp+=len(oa-ta); fn+=len(ta-oa); ptp+=len(ours&theirs); pfp+=len(ours-theirs); pfn+=len(theirs-ours)
        items.append({"item":item,"notice":k['id'],"extraction":sorted(ours),"reader":r,
                      "only_extraction":sorted(oa-ta),"only_reader":sorted(ta-oa)})
    sc=lambda t,f,g:{"tp":t,"fp":f,"fn":g,"precision":round(t/(t+f),3) if t+f else None,"recall":round(t/(t+g),3) if t+g else None}
    out["readings"].append({"reading":n,"description":desc,"held_out":False,  # since rules v3 no reading is held out (Neon M1C-P3-07)
                             "items":items,
        "article_level":sc(tp,fp,fn),"article_and_paragraph":sc(ptp,pfp,pfn)})
flag=[]
for k,e in cur.items():
    if any(listed(a,p) for a,p in e['provisions']):
        r=answers.get(k)
        der=[x for x in (r['derogated_from'] if r else []) if listed(x['article'],x['paragraph'])]
        flag.append({"notice":k,"state":lab[k][0],"date":lab[k][1],"listed_named":[x for x in e['provisions'] if listed(*x)],
                     "reader_derogated_from_listed":der,"read":r is not None,"reader_notes":r.get('notes','') if r else ''})
out["names_listed"]=flag
# Every notice read in any reading whose reader found a derogation from a provision listed in article 4 (2),
# whether or not the extraction flags it (Neon, M1-RT-01: built from all answers, not from the flagged notices).
out["read_notices"]=sorted(answers)
out["reader_derogates_listed"]=[{"notice":k,"derogated_from_listed":der} for k,r in sorted(answers.items())
    for der in [[x for x in r['derogated_from'] if listed(x['article'],x['paragraph'])]] if der]
json.dump(out,open(L+'/data/second_reading.json','w'),ensure_ascii=False,indent=1)
for rd in out["readings"]:
    print(rd["reading"], rd["article_level"], rd["article_and_paragraph"])
    for it in rd["items"]:
        if it["only_extraction"] or it["only_reader"]: print('   ',it["item"],it["notice"],'extraction only',it["only_extraction"],'reader only',it["only_reader"])
print('flagged',len(flag),'reader-derogated',[f['notice'] for f in flag if f['reader_derogated_from_listed']],'unread',[f['notice'] for f in flag if not f['read']])
