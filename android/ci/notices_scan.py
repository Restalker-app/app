import re,sys
rows=[]; cls=meth=None; own=tot=0
inv={}
try:
    for l in open(sys.argv[2],errors='replace'):
        m=re.match(r'^(\S+) -> (\S+):$',l)
        if m: inv[m[2]]=m[1]
except Exception as e: print('no mapping',e)
last={}
for l in open(sys.argv[1],errors='replace'):
    m=re.search(r"Class descriptor\s*: 'L([^;]+);'",l)
    if m: cls=m[1].replace('/','.'); continue
    m=re.match(r"\s+name\s*: '([^']+)'",l)
    if m: meth=m[1]; last={}; continue
    m=re.search(r'\|[0-9a-f]+: const/?\w* (v\d+), #\w+ (-?\d+)',l)
    if m: last[m[1]]=int(m[2])
    if 'Landroid/view/Window;.set' in l and re.search(r'set(StatusBarColor|NavigationBarColor|NavigationBarDividerColor|StatusBarContrastEnforced|NavigationBarContrastEnforced|DecorFitsSystemWindows)',l) or 'layoutInDisplayCutoutMode' in l and 'iput' in l:
        w=re.search(r'(set\w+|layoutInDisplayCutoutMode)',l)[1]; v=''
        if w[0]=='l': r=re.search(r'iput (v\d+)',l); v='= %s'%last.get(r and r[1],'?')
        rows.append((w+v,inv.get(cls,cls)+'.'+str(meth),cls))
print('== deprecated window calls left in the store file:',len(rows))
for r in sorted(set(rows)): print('  ',*r)
n=len(inv); same=sum(1 for k,v in inv.items() if k==v); mine=sum(1 for v in inv.values() if v.startswith('com.restalker'))
print('== classes',n,'kept under their own name',same,'of them Restalker',sum(1 for k,v in inv.items() if k==v and v.startswith('com.restalker')),'| Restalker classes in all',mine)
