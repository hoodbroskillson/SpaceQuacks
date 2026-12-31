"""Static offline film selector and readable companion paper."""
from pathlib import Path
from base64 import b64encode
from html import escape
import re,hashlib,json
ROOT=Path(__file__).resolve().parents[1]
WEB=ROOT/'web'
OUT=ROOT/'Evidence'/'Storm'
WATCH=ROOT/'Watch'
STEMS=['Early-Trim','Wind-Check','Six-Readings']

def plain(p):
    return p.read_text(encoding='utf-8-sig')

def data(raw,kind):
    return 'data:'+kind+';base64,'+b64encode(raw).decode('ascii')

def fonts():
    rules=[]
    for name,base,weights in [('Tight','barlow-condensed',[800,900]),('Barlow','barlow',[500,700,800]),('Mono','ibm-plex-mono',[600])]:
        for w in weights:
            b=(WEB/'fonts'/f'{base}-latin-{w}-normal.woff2').read_bytes()
            rules.append('@font-face{font-family:'+name+';font-weight:'+str(w)+';font-display:swap;src:url('+data(b,'font/woff2')+') format("woff2")}')
    return '\n'.join(rules)

def subs(key):
    raw=plain(WATCH/(key+'.srt')).strip()
    stamp=r'(\d\d):(\d\d):(\d\d),(\d\d\d)'
    def ms(v):
        h,m,s,t=map(int,v)
        return 1000*(h*3600+m*60+s)+t
    last=0
    for j,entry in enumerate(raw.split('\n\n')):
        i,t,*body=entry.splitlines()
        assert int(i)==j+1 and body and max(map(len,body))<=42
        a,b=re.fullmatch(stamp+' --> '+stamp,t).groups()[:4],re.fullmatch(stamp+' --> '+stamp,t).groups()[4:]
        start,end=ms(a),ms(b)
        assert last<=start<end<=24000 and start-last<100
        last=end
    assert last==24000
    cues=re.sub(r'(\d\d:\d\d:\d\d),(\d{3})',r'\1.\2',raw)
    cues=re.sub(r'(?m)^(.* --> .*)$',r'\1 line:21% align:center size:98%',cues)
    return data(('WEBVTT\n\n'+cues+'\n').encode(),'text/vtt')

def inline(raw,base):
    # Deliberately narrow dialect for the local report. Escape all text first.
    text=escape(raw,quote=False)
    def link(match):
        name,path=match.groups()
        if not path.startswith('https://'):
            assert (base/path).is_file(),path
            assert (base/path).resolve().is_relative_to(ROOT)
        return '<a href="'+escape(path,quote=True)+'">'+name+'</a>'
    text=re.sub(r'\[([^\]]+)\]\(([^)]+)\)',link,text)
    text=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',text)
    return re.sub(r'\x60([^\x60]+)\x60',r'<code>\1</code>',text)

def paper(src,styles,mark,credit=False):
    path=src.parent;tohtml=lambda s:inline(s,path)
    blocks=re.split(r'\n\s*\n',plain(src).strip())
    h=blocks.pop(0)
    assert h.startswith('# ') and '\n' not in h
    title=h[2:];body=[];links=[]
    for record in blocks:
        if record.startswith('## '):
            key='part'+str(len(links)+1)
            text=tohtml(record[3:])
            body.append(f'<h2 id="{key}">{text}</h2>')
            links.append(f'<a href="#{key}">{text}</a>')
        elif record.startswith('### '):body.append('<h3>'+tohtml(record[4:])+'</h3>')
        elif record.startswith('|'):
            head,align,*rows=[[x.strip() for x in row.strip('|').split('|')] for row in record.splitlines()]
            assert all(len(row)==len(head) for row in [align,*rows])
            def line(r,tag):
                return '<tr>'+''.join('<'+tag+(' scope="col"' if tag=='th' else '')+
                    (' class="r"' if align[j].endswith(':') else '')+'>'+tohtml(v)+'</'+tag+'>' for j,v in enumerate(r))+'</tr>'
            body.append('<div class="scroll" tabindex="0"><table><thead>'+line(head,'th')+'</thead><tbody>'+
                 ''.join(line(r,'td') for r in rows)+'</tbody></table></div>')
        elif record.startswith(('- ','1. ')):
            tag='ul' if record[0]=='-' else 'ol'
            lines=[re.sub(r'^(?:-|\d+\.) ','',s) for s in record.splitlines()]
            body.append('<'+tag+'>'+''.join('<li>'+tohtml(s)+'</li>' for s in lines)+'</'+tag+'>')
        else:body.append('<p>'+tohtml(record)+'</p>')
    base='../' if credit else '../../'
    k='SpaceQuacks &nbsp;/&nbsp; Credits' if credit else 'Storm Lab &nbsp;/&nbsp; Research notes'
    original='<a href="'+src.name+'" download>Download Markdown &darr;</a>'
    haveFilms=all((WATCH/(name+'-X.mp4')).is_file() for name in STEMS)
    back=base+('Play.html' if haveFilms else 'Storm.html')
    html=f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} · SpaceQuacks</title><link rel="icon" href="{mark}">
<style>{styles}</style></head><body>
<header><a class="logo" href="{back}"><img src="{mark}" alt="">SPACE<b>QUACKS</b></a><a href="{base}Storm.html">Open simulator &#8599;</a></header>
<main><div class="cap">{k}</div><h1>{escape(title)}</h1><div class="paper"><aside>{''.join(links)}{original}</aside>
<article>{''.join(body)}</article></div></main></body></html>'''
    src.with_suffix('.html').write_bytes(html.encode())

def build():
    marks=data((WEB/'mark.svg').read_bytes(),'image/svg+xml')
    css=fonts()
    styles=css+'\n'+plain(WEB/'paper.css')
    paper(OUT/'REPORT.md',styles,marks)
    paper(ROOT/'Notices/README.md',styles,marks,True)
    if not all((WATCH/(name+'-X.mp4')).exists() for name in STEMS):return
    page=plain(WEB/'showcase.html').replace('{{mark}}',marks).replace('{{font}}',css)
    page=page.replace('{{trim}}',subs('Early-Trim')).replace('{{wind}}',subs('Wind-Check')).replace('{{six}}',subs('Six-Readings'))
    assert '{{' not in page
    for stem in STEMS:
        assert (WATCH/(stem+'-Cover.jpg')).stat().st_size>10000
        expected=json.loads(plain(OUT/(stem.lower()+'-film.json')))[0]
        assert expected['sha256']==hashlib.sha256((WATCH/(stem+'-X.mp4')).read_bytes()).hexdigest()
    (ROOT/'Play.html').write_bytes(page.encode())
    print('Offline films, subtitles, study and credits are ready.')
if __name__=='__main__':build()
