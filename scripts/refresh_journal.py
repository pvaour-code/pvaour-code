"""Generate self-hosted SVG assets from GitHub's public contribution calendar.
No private repository data is published. Fail closed if restricted contributions appear.
"""
import datetime as dt
import json, os, pathlib, sys, urllib.request
from html import escape
import xml.etree.ElementTree as ET

QUERY="""query($login:String!) { user(login:$login) {
 contributionsCollection { restrictedContributionsCount contributionCalendar {
 totalContributions weeks { contributionDays { date contributionCount } } } } } }"""
def fetch(login):
 token=os.environ.get('GITHUB_TOKEN')
 if not token: raise RuntimeError('GITHUB_TOKEN is required')
 req=urllib.request.Request('https://api.github.com/graphql',
     data=json.dumps({'query':QUERY,'variables':{'login':login}}).encode(),
     headers={'Authorization':'Bearer '+token,'Content-Type':'application/json','User-Agent':'VAREN-Public-Journal/1.0'})
 with urllib.request.urlopen(req,timeout=30) as response:
  answer=json.load(response)
 if answer.get('errors'): raise RuntimeError('GitHub rejected the contribution query')
 c=answer['data']['user']['contributionsCollection']
 if c['restrictedContributionsCount']: raise RuntimeError('Restricted contributions returned; preserve previous public snapshot')
 cal=c['contributionCalendar']
 days={item['date']:item['contributionCount'] for week in cal['weeks'] for item in week['contributionDays']}
 assert days and sum(days.values())==cal['totalContributions']
 return days
def render(days,stamp,animated):
 total=sum(days.values()); active=sum(v>0 for v in days.values())
 assert 300<=len(days)<=370 and all(type(v) is int and v>=0 for v in days.values())
 start=dt.date.fromisoformat(min(days)); end=dt.date.fromisoformat(max(days)); start-=dt.timedelta(days=(start.weekday()+1)%7)
 out=['<svg xmlns="http://www.w3.org/2000/svg" width="700" height="338" viewBox="0 0 700 338" role="img" aria-labelledby="title desc">',
 f'<title id="title">Public build journal</title><desc id="desc">{total} contributions across {active} active days, verified snapshot {escape(stamp)}.</desc>',
 '<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#101B2C"/><stop offset="1" stop-color="#070B12"/></linearGradient></defs><rect x="1" y="1" width="698" height="336" rx="19" fill="url(#bg)" stroke="#314764" stroke-width="2"/>']
 def txt(x,y,s,size,color="#B9C8DF",weight=400):
  out.append(f'<text x="{x}" y="{y}" font-family="Arial,Helvetica,sans-serif" font-size="{size}" fill="{color}" font-weight="{weight}">{escape(str(s))}</text>')
 txt(34,44,'BUILD JOURNAL / PUBLIC DATA',20,'#38D9F5',700)
 txt(34,105,total,57,'#F1F5FF',700); txt(125,85,'Contributions',22,'#F1F5FF',700); txt(125,108,'Rolling year · GitHub',16)
 txt(505,95,active,41,'#85B5FF',700);txt(505,116,'Active days',16)
 for key,count in sorted(days.items()):
  d=dt.date.fromisoformat(key); delta=(d-start).days; week,weekday=divmod(delta,7)
  color='#172438' if count==0 else '#305D80' if count<3 else '#248FB3' if count<6 else '#38D9F5'
  x=34+week*11.9; y=157+weekday*14
  out.append(f'<rect x="{x:.1f}" y="{y}" width="9.8" height="10" rx="2" fill="{color}"><title>{key}: {count}</title>')
  if animated and count>0:out.append(f'<animate attributeName="opacity" values=".5;1;.5" dur="{3+week%4}s" repeatCount="indefinite"/>')
  out.append('</rect>')
 months=set();last_label=-5
 for key in sorted(days):
  d=dt.date.fromisoformat(key); m=(d.year,d.month);week=(d-start).days//7
  if m not in months:
   months.add(m)
   if week<51 and week-last_label>=4:
    txt(34+week*11.9,147,d.strftime('%b'),11); last_label=week
 out.append('<path d="M34 273H666" stroke="#334A66"/>')
 txt(34,301,'Snapshot: '+stamp,17,'#F1F5FF',700);txt(34,324,'Open GitHub activity for current totals. No private data.',15)
 out.append('</svg>');s=''.join(out);ET.fromstring(s);return s
def main():
 if '--snapshot' in sys.argv:
  end=dt.date(2026,12,28); start=dt.date(2025,12,28)
  days={(start+dt.timedelta(days=i)).isoformat():0 for i in range((end-start).days+1)}
  days.update({'2026-05-09':4,'2026-09-28':1,'2026-11-19':8,'2026-11-21':2,'2026-12-28':10})
  dest=pathlib.Path(__file__).parent/'out'; stamp='28 Dec 2026'
 else:
  days=fetch('pvaour-code'); dest=pathlib.Path('assets/obsidian-lab'); stamp=dt.datetime.now(dt.timezone.utc).strftime('%d %b %Y')
 assert dest.is_dir()
 for m in (False,True):
  name='journal-motion.svg' if m else 'journal-static.svg'
  (dest/name).write_text(render(days,stamp,m),encoding='utf-8')
if __name__=='__main__': main()
