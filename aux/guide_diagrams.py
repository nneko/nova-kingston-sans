"""Measured SVG construction plates for the design specification."""
from functools import lru_cache
from math import hypot, tan, radians
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from construction import glyph


def num(value):
    return f'{value:.2f}'.rstrip('0').rstrip('.')


@lru_cache(None)
def bounds(font, char):
    pen = BoundsPen(None)
    font.draw_glyph_with_pen(font.get_nominal_glyph(ord(char)), pen)
    return pen.bounds


def edges(font, char):
    pen = RecordingPen()
    font.draw_glyph_with_pen(font.get_nominal_glyph(ord(char)), pen)
    for op, pts in pen.value:
        if op in ('lineTo', 'curveTo'):
            yield (previous, *pts)
        if pts:
            previous = pts[-1]


def rule(x,y,u,v,kind='guide'):
    return f'<line class="{kind}" x1="{x:g}" y1="{y:g}" x2="{u:g}" y2="{v:g}"/>'


def dot(x,y):
    return f'<circle class="node" cx="{x:g}" cy="{y:g}" r="4"/>'


def text(x,y,s,anchor='start'):
    return f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}">{s}</text>'


def span(x,y,u,v):
    return rule(x,y,u,v,'measure')+dot(x,y)+dot(u,v)


def frame(title, body, height, kind):
    return (f'<div class="scroll"><svg xmlns="http://www.w3.org/2000/svg" class="construction {kind}" '
            f'viewBox="0 0 1000 {height}" role="img" aria-label="{title}"><title>{title}</title>{body}</svg></div>')


def guides(font,y,z):
    return ''.join(rule(12,y-h*z,988,y-h*z,'baseline' if h==0 else 'guide')
                   for h in (bounds(font,'H')[3],bounds(font,'o')[3],0))


def levels(font, style):
    # Separate callouts for the ascender and cap, which nearly coincide.
    z,base=.114,226
    cap,body,asc,desc=[bounds(font,c)[i] for c,i in [('H',3),('o',3),('b',3),('p',1)]]
    ink=''
    for c,centre in zip('Hoxbp',(119,265,402,542,680)):
        left,_,right,_=bounds(font,c)
        ink+=glyph(font,c,centre-(left+right)*z/2,base,z)
    for name,h in [('Cap',cap),('x-height',body),('Baseline',0),('p foot',desc)]:
        yy=base-z*h
        ink+=rule(22,yy,775,yy,'baseline' if not h else 'guide')+text(793,yy+6,name)+text(977,yy+6,num(h),'end')
    yy=base-z*asc
    ink+=rule(466,yy,624,yy,'measure')+rule(545,yy,545,31,'measure')
    ink+=text(545,23,'b top  '+num(asc),'middle')
    return frame(style+' · Hoxbp · heights in font units',ink,301,'levels')


def stem(font, style):
    cap=bounds(font,'H')[3]
    shear=tan(radians(10)) if style=='Italic' else 0
    lines=[e for e in edges(font,'H') if len(e)==2]
    y=.76*cap
    xs=sorted(a+(b-a)*(y-c)/(d-c) for (a,c),(b,d) in lines if min(c,d)<y<max(c,d))
    if len(xs)!=4:
        raise ValueError((style,'H post crossings',xs))
    left,right=xs[:2]
    centre=(xs[0]+xs[-1])/2
    bars=sorted(c for (a,c),(b,d) in lines if abs(c-d)<.01 and
                min(a,b)<centre+(c-y)*shear<max(a,b))
    if len(bars)!=2:
        raise ValueError((style,'H bar crossings',bars))
    lo,hi=bars
    z,base=.18,320
    x=220-centre*z
    u,v=x+left*z,x+right*z
    yy=base-z*y
    mid=x+z*(centre+((lo+hi)/2-y)*shear)
    top,bottom=base-z*hi,base-z*lo
    body=glyph(font,'H',x,base,z)
    body+=span(u,yy,v,yy)+rule(v,yy,464,yy,'measure')
    body+=text(481,yy+6,'Post at 76% of cap height')+text(960,yy+6,num(right-left),'end')
    body+=span(mid,top,mid,bottom)+rule(mid,bottom,464,bottom,'measure')
    body+=text(481,bottom+6,'Bar at centre')+text(960,bottom+6,num(hi-lo),'end')
    body+=rule(24,base,464,base,'baseline')+text(481,base+6,'Baseline')+text(960,base+6,'0','end')
    return frame(style+' · H post and bar in font units',body,354,'post')


def terminal(font):
    cap=bounds(font,'H')[3]
    # Upper left corner of the right post. Keep the actual cubic handles.
    a,b,c,d=next(e for e in edges(font,'H') if len(e)==4 and
                 abs(e[-1][1]-cap)<.01 and e[0][1]<cap-1 and e[0][0]<e[-1][0])
    radius=d[0]-a[0]
    flat=next(abs(x-u) for (x,y),(u,v) in (e for e in edges(font,'H') if len(e)==2)
              if abs(y-cap)<.01 and abs(v-cap)<.01)
    z=176/radius
    def project(p):
        return (98+(p[0]-a[0])*z,70+(cap-p[1])*z)
    p,q,r,s=map(project,(a,b,c,d))
    curve=' '.join('%g,%g'%xy for xy in (q,r,s))
    body=f'<path class="edge" fill="none" d="M98 302 L98 246 C{curve} H425"/>'
    body+=span(*p,*q)+span(*r,*s)+rule(*s,274,246)+rule(*p,274,246)+dot(274,246)
    body+=text(186,273,'r  '+num(radius),'middle')
    for i,(name,value) in enumerate([('Exposed radius',radius),('Tangent handle',b[1]-a[1]),('Top flat',flat),('Post width',flat+2*radius)]):
        body+=text(493,84+i*57,name)+text(950,84+i*57,num(value),'end')
    return frame('Regular · H terminal enlarged, in font units',body,330,'corner')


def geometry(font):
    # Compare the contour with its chord. All samples use the Regular outlines.
    def place(c,centre):
        a,_,b,_=bounds(font,c)
        x=centre-.235*(a+b)/2
        return glyph(font,c,x,425,.235),lambda p:(x+.235*p[0],425-.235*p[1])
    def endpoints(c):
        return [e[-1] for e in edges(font,c)]
    ink,xy=place('A',246)
    cap=bounds(font,'A')[3]
    arc=sorted(p for p in endpoints('A') if .24*cap<p[1]<.28*cap)
    l,m,r=arc[0],max(arc,key=lambda p:p[1]),arc[-1]
    ink+=span(*xy(l),*xy(r))+dot(*xy(m))
    ink+=text(246,470,'A · rise above chord  '+num(m[1]-(l[1]+r[1])/2),'middle')
    n,xy=place('n',750)
    start,end=max((e for e in edges(font,'n') if len(e)==2),key=lambda e:min(e[0][1],e[1][1]))
    curve=next(e for e in edges(font,'n') if e[0]==end and len(e)==4)
    ink+=n+span(*xy(start),*xy(end))
    for a,b in (curve[:2],curve[-2:]):
        ink+=rule(*xy(a),*xy(b),'measure')+dot(*xy(b))
    ink+=text(750,470,'n · level shoulder  '+num(abs(end[0]-start[0])),'middle')
    return frame('Regular · A crossbar and n shoulder',ink,498,'arches')+diagonals(font,place)


def diagonals(font,place):
    ink,xy=place('M',246)
    lines=[e for e in edges(font,'M') if len(e)==2 and abs(e[0][0]-e[1][0])>300 and
           (e[1][1]-e[0][1])*(e[1][0]-e[0][0])<0]
    (a,b),(c,d)=lines
    dx,dy=b[0]-a[0],b[1]-a[1]
    nx,ny=-dy/hypot(dx,dy),dx/hypot(dx,dy)
    vx,vy=d[0]-c[0],d[1]-c[1]
    widths=[]
    for t in (.25,.5,.75):
        x,y=a[0]+dx*t,a[1]+dy*t
        w=((c[0]-x)*vy-(c[1]-y)*vx)/(nx*vy-ny*vx)
        widths.append(num(abs(w)))
        ink+=span(*xy((x,y)),*xy((x+w*nx,y+w*ny)))
    ink+=text(246,470,'M · '+'  /  '.join(widths),'middle')
    n,xy=place('N',750)
    # Endpoints of the long descending upper edge, excluding join fillets.
    run=[e for e in edges(font,'N') if e[-1][0]-e[0][0]>75 and e[0][1]-e[-1][1]>75]
    ink+=n+span(*xy(run[0][0]),*xy(run[-1][-1]))
    ink+=text(750,470,'N · descending chord','middle')
    return frame('Regular · M normal widths and N chord',ink,498,'diagonals')
