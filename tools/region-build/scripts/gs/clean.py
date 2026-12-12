import re,sys
t=open(sys.argv[1],encoding='utf-8').read()
t=re.sub(r'<ref[^>]*?/>','',t); t=re.sub(r'<ref[^>]*>.*?</ref>','',t,flags=re.S)
t=re.sub(r'\{\{(?:lang|langx)\|[a-z-]+\|([^}|]*)[^}]*\}\}',r'\1',t)
for _ in range(4): t=re.sub(r'\{\{[^{}]*\}\}','',t)
t=re.sub(r'\[\[(?:File|Image)[^\]]*(?:\[\[[^\]]*\]\][^\]]*)*\]\]','',t)
t=re.sub(r'\[\[([^\]|]*\|)?([^\]]*)\]\]',r'\2',t)
t=re.sub(r"'''?",'',t); t=re.sub(r'<!--.*?-->','',t,flags=re.S)
print(t)
