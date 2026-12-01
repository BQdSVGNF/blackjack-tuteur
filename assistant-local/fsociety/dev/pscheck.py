import re, sys
from collections import defaultdict
s=open(sys.argv[1],encoding='utf-8-sig').read()
n=len(s); i=0; stack=[]; errs=[]; ml=[]
pairs={'(':')','{':'}','[':']'}
SQ="'\u2018\u2019\u201a\u201b"; DQ='"\u201c\u201d\u201e'
def ln(k): return s.count('\n',0,k)+1
code_chars=[]
while i<n:
    ch=s[i]
    if s.startswith("@'\n",i): j=s.index("\n'@",i)+3; code_chars.append(' '*(j-i)); i=j; continue
    if s.startswith('<#',i): j=s.index('#>',i)+2; code_chars.append(re.sub(r'[^\n]',' ',s[i:j])); i=j; continue
    if ch=='#': j=s.index('\n',i); code_chars.append(' '*(j-i)); i=j; continue
    if ch in SQ:
        j=i+1
        while True:
            if s[j] in SQ and s[j+1:j+2] in SQ and s[j+1:j+2]: j+=2; continue
            if s[j] in SQ: break
            j+=1
        if '\n' in s[i:j]: ml.append(ln(i))
        code_chars.append("''"+' '*(j-i-1)); i=j+1; continue
    if ch in DQ:
        j=i+1; depth=0
        while True:
            if s[j]=='`': j+=2; continue
            if s.startswith('$(',j): depth+=1; j+=2; continue
            if s[j]=='(' and depth: depth+=1
            if s[j]==')' and depth: depth-=1; j+=1; continue
            if s[j] in DQ and not depth:
                if s[j+1:j+2] in DQ and s[j+1:j+2]: j+=2; continue
                break
            j+=1
        if '\n' in s[i:j]: ml.append(ln(i))
        # keep variables inside double quoted strings for var analysis
        code_chars.append(s[i:j+1]); i=j+1; continue
    if ch=='`': code_chars.append(s[i:i+2]); i+=2; continue
    if ch in pairs: stack.append((ch,ln(i)))
    elif ch in ')}]':
        if not stack: errs.append(('extra',ch,ln(i)))
        else:
            o,l=stack.pop()
            if pairs[o]!=ch: errs.append(('mismatch',o,l,ch,ln(i)))
    code_chars.append(ch); i+=1
print('brackets errors',errs[:5],'unclosed',stack[:5],'multiline strings',ml)
code=''.join(code_chars)
# per function variable case collisions
funcs=[(m.start(), m.group(1)) for m in re.finditer(r'\nfunction ([\w-]+)', code)]
def varset(txt):
    d=defaultdict(set)
    for v in re.findall(r'\$(?:script:)?([A-Za-z_][A-Za-z0-9_]*)', txt): d[v.lower()].add(v)
    return d
for k,(st,name) in enumerate(funcs):
    en=funcs[k+1][0] if k+1<len(funcs) else len(code)
    d=varset(code[st:en])
    bad={a:b for a,b in d.items() if len(b)>1}
    if bad: print('case collision in',name,bad)
# automatic variables used as locals
auto={'input','args','error','host','matches','pwd','profile','home','this','event','sender','switch','foreach','psitem','iswindows','pid','null','true','false'}
for m in re.finditer(r'\$([A-Za-z_]\w*)\s*=(?!=)', code):
    if m.group(1).lower() in auto: print('assign to automatic var', m.group(1), 'line', code.count('\n',0,m.start())+1)
# functions defined twice / called but undefined
defs=re.findall(r'\nfunction ([\w-]+)', code)
dups={d for d in defs if defs.count(d)>1}; print('duplicate functions', dups)
called=set(re.findall(r'(?<![\w$.-])((?:Invoke|Show|Get|Draw|Write|Read|New|Test|Update|Clear|Send|Enter|Switch|Resolve|Convert|Protect|Unprotect|Format|Sync|Wait|Out|Restore|Initialize|Scale|Build)-[A-Za-z0-9]+)', code))
builtin={'Get-Item','Get-Content','Get-Date','Get-FileHash','Get-NetIPAddress','Get-DnsClientServerAddress','Get-NetNeighbor','Get-Acl','Get-AuthenticodeSignature','Get-ChildItem','Write-Host','Get-NetRoute','Test-Path','New-Object','Clear-Host'}
print('undefined', sorted(c for c in called if c not in defs and c not in builtin))
