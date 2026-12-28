"""Build a source index from the repository root. Never import app settings."""
import ast, re, html
from pathlib import Path
from collections import defaultdict
sections=defaultdict(list)
def add(group,path,line,label):
    sections[group].append(f'<tr><td>{html.escape(label)}</td><td>{path.as_posix()} · {line}</td></tr>')
for root in ('apps','accounts','pages','django_project'):
    for p in Path(root).rglob('*.py'):
        if not re.search(r'urls|forms|views|services|selectors|models',str(p)) or any(x in str(p) for x in ['test','legacy','migration','__pycache__']): continue
        s=p.read_text(encoding='utf-8-sig')
        for n in ast.walk(ast.parse(s)):
            if isinstance(n,ast.ClassDef) and 'Form' in n.name:
                add('Forms',p,n.lineno,n.name+' · '+', '.join(a.targets[0].id for a in n.body if isinstance(a,ast.Assign) and isinstance(a.targets[0],ast.Name) and isinstance(a.value,ast.Call)))
            if isinstance(n,ast.Call):
                f=ast.unparse(n.func).split('.')[-1]
                if f in ('path','re_path') and len(n.args)>=2:
                    add('Routes',p,n.lineno,ast.unparse(n.args[0])+' → '+ast.unparse(n.args[1])+' '+next((ast.unparse(k.value) for k in n.keywords if k.arg=='name'),''))
                if f in ('ValidationError','add_error','PermissionDenied','error') and n.args:
                    add('Validation and permissions',p,n.lineno,ast.unparse(n.args[-1])[:180])
for p in Path('templates').rglob('*.html'):
    if 'platform_' in str(p):continue
    s=p.read_text(encoding='utf-8-sig')
    add('Templates and controls',p,1,p.stem+' · '+' / '.join(dict.fromkeys(re.sub(r'<[^>]*>|{%.*?%}','',t).strip()[:65] for t in re.findall(r'<(?:a|button)\b[^>]*>(.*?)</(?:a|button)>',s,re.S)))[:480])
out='<meta charset=utf-8><title>Rokkad source inventory</title><style>body{font:15px/1.5 system-ui;margin:4%;color:#183547}summary{font-size:21px;padding:14px;cursor:pointer}td{border-bottom:1px solid #ddd;padding:7px;overflow-wrap:anywhere}table{table-layout:fixed;width:100%}input{padding:12px;width:100%}</style><a href="index.html">← Review</a><h1>Source inventory · dc1813f9 + working tree</h1>Static declarations including partials, redirects and internal actions. Reachability varies by role and flags. Dynamic labels and runtime fields need manual verification.<p><input placeholder="Filter by module, action or filename" oninput="for(let r of document.querySelectorAll(\'tr\'))r.hidden=!r.textContent.toLowerCase().includes(this.value.toLowerCase())">'
for k,v in sections.items():
    print(k,len(v))
    out+=f'<details><summary>{k} · {len(v)}</summary><table>'+''.join(sorted(v))+'</table></details>'
Path(__file__).with_name('inventory.html').write_text(out,encoding='utf8')
