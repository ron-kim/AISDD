import re,sys
src,dst=sys.argv[1],sys.argv[2]
s=open(src).read()
def tx(css):
    css=re.sub(r'[\d.]+px (solid|dashed) var\(--pencil\)',r'1px \1 var(--line)',css)
    css=re.sub(r'[\d.]+px (solid|dashed) (var\(--(?:blue|red|green|marker)\))',r'1.5px \1 \2',css)
    css=re.sub(r'-?[\d.]+px -?[\d.]+px 0 var\(--(pencil|red|blue)\)','var(--soft)',css)
    css=re.sub(r'rotate\(-?(?:[0-6](?:\.\d+)?|\.\d+)deg\)','rotate(0deg)',css)
    css=css.replace('wavy','solid')
    css=css.replace('background-image:radial-gradient(var(--rule) 1px,transparent 1.2px)','background-image:none')
    return css
s=re.sub(r'(<style[^>]*>)(.*?)(</style>)',lambda m:m.group(1)+tx(m.group(2))+m.group(3),s,flags=re.S)
s=s.replace('family=Kalam:wght@400;700&family=Patrick+Hand&','family=Nunito:wght@600;700;800&family=Kalam:wght@400;700&family=Patrick+Hand&')
add=open(sys.argv[3]).read()
s+=add
open(dst,'w').write(s)
