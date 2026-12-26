"""Trace whole glyphs and details from the very same Regular outlines."""
from math import hypot
from fontTools.misc.bezierTools import curveLineIntersections
from guide_diagrams import bounds, edges, frame, text, num, span, dot, rule
from construction import glyph


def mapped(x,y,z):
    return lambda p: (x+z*p[0],y-z*p[1])


def trace(segments, project, kind='trace',handles=False):
    art=''
    for edge in segments:
        pts=[project(p) for p in edge]
        cmd='M%g,%g'%pts[0]+(' C' if len(pts)==4 else ' L')+' '.join('%g,%g'%p for p in pts[1:])
        art+=f'<path class="{kind}" d="{cmd}" fill="none"/>'
        if handles and len(pts)==4:
            for a,b in [(pts[0],pts[1]),(pts[-1],pts[-2])]:
                art+=rule(*a,*b,'measure')+dot(*b)
            art+=dot(*pts[0])+dot(*pts[-1])
    return art


def terminals(font):
    # The upper and lower free ends are separated by the open counter.
    shapes={c:list(edges(font,c)) for c in 'HcoeanA'}
    def zones(c):
        es=shapes[c]
        if c in 'Hn':
            return [('flat-end',[e for e in es if max(y for x,y in e)<60 or
                     (c=='H' and min(y for x,y in e)>1500)])]
        if c=='c':
            return [('trace',[e for e in es if min(x for x,y in e)>840])]
        if c=='e':
            return [('trace',[e for e in es if min(x for x,y in e)>930 and max(y for x,y in e)<300])]
        if c=='o':
            return [('bowl',es)]
        return [('bowl',[e for e in es if len(e)==4 and max(y for x,y in e)>900])]
    art=''
    for c,cx in zip('Hcoean',(100,262,421,606,755,905)):
        a,b,r,t=bounds(font,c)
        z=.128
        x=cx-(a+r)*z/2
        art+=glyph(font,c,x,236,z)
        for kind,group in zones(c):
            art+=trace(group,mapped(x,236,z),kind)
    art+=trace([e for e in shapes['n'] if len(e)==4 and max(y for x,y in e)>900 and
                abs(e[-1][0]-e[0][0])>200],mapped(x,236,z),'bowl')
    for cx,name in zip((100,262,421,606,755,905),('Flat','Two tips','Loop','Open tip','Bowl','Turn + foot')):
        art+=text(cx,282,name,'middle')
    result=frame('Hco ean · post corners, curved ends and continuous bowls',art,310,'assembly')
    # Enlarge the actual curves. Keep the straight run into each fillet.
    foot=[e for e in shapes['n'] if max(y for x,y in e)<60 and e[0][0]<400]
    crown=[e for e in shapes['A'] if min(y for x,y in e)>1400]
    art=''
    for cx,group,kind,name in [(250,foot,'flat-end','n · two turns and a flat'),(750,crown,'trace','A · continuous crown')]:
        xs=[p[0] for e in group for p in e]
        ys=[p[1] for e in group for p in e]
        z=316/(max(xs)-min(xs))
        pos=mapped(cx-(max(xs)+min(xs))*z/2,50+max(ys)*z,z)
        art+=trace(group,pos,kind,True)
        art+=text(cx,239,name,'middle')
        value=(abs(foot[1][1][0]-foot[1][0][0]) if group is foot else max(ys)-min(ys))
        art+=text(cx,272,('Contact  ' if group is foot else 'Rise  ')+num(value),'middle')
    result+='<h3>Two turns or one continuous crown?</h3><p>On n, keep a flat between two quarter turns. On A, carry each diagonal into the crown on its tangent. The two halves meet horizontally at the apex. Measure the rise from the tangent points.</p>'
    result+=frame('Regular · foot flat and crown rise in font units',art,303,'turns')
    art=''
    for cx,c in [(250,'c'),(750,'e')]:
        a,b,r,t=bounds(font,c)
        z=.30
        x=cx-(a+r)*z/2
        pos=mapped(x,382,z)
        art+=glyph(font,c,x,382,z)
        for kind,group in zones(c):
            art+=trace(group,pos,kind)
        # A vertical cut 60 units inside the rightmost ink, between facing surfaces.
        cut=r-60
        hits=[]
        for e in shapes[c]:
            if len(e)==4:
                hits.extend(p.pt[1] for p in curveLineIntersections(e,((cut,-100),(cut,t+100))))
            elif min(e[0][0],e[1][0])<cut<max(e[0][0],e[1][0]):
                hits.append(e[0][1]+(cut-e[0][0])*(e[1][1]-e[0][1])/(e[1][0]-e[0][0]))
        if len(hits)!=4:
            raise ValueError((c,cut,hits))
        _,low,high,_=sorted(hits)
        art+=span(*pos((cut,low)),*pos((cut,high)))
        art+=text(cx,430,c+' · opening  '+num(high-low),'middle')
    result+='<h3>Keep the counter open</h3><p>Follow the outside of c around each tip and back into the bowl. On e, turn the lower tip towards the underside of the bar. Preserve the white channel as the stroke gains weight. Measure vertically 60 units inside each right ink edge.</p>'
    return result+frame('Regular · vertical aperture 60 units inside the right ink edge',art,462,'apertures')


def accents(font):
    cap=bounds(font,'H')[3]
    body=bounds(font,'o')[3]
    result=''
    for group,caption in [('Ááấ','Above · capital, lowercase and stacked tone'),('ĄŖg','Below · joined hook, detached mark and descender'),('[({','Delimiter alignment · square, round and curly')]:
        art=''
        for i,c in enumerate(group):
            a,b,r,t=bounds(font,c)
            cx=155+330*i
            z=.147
            baseline=378 if group=='Ááấ' else 308
            x=cx-(a+r)*z/2
            pos=mapped(x,baseline,z)
            art+=glyph(font,c,x,baseline,z)
            ref=body if c in 'áấg' else cap
            if group!='ĄŖg':
                art+=rule(cx-131,baseline-z*ref,cx+132,baseline-z*ref)
                art+=span(*pos((r+80,t)),*pos((r+80,ref)))
            if group!='Ááấ':
                art+=rule(cx-131,baseline,cx+132,baseline,'baseline')+span(*pos((r+80,b)),*pos((r+80,0)))
            label=('Top +'+num(t-ref) if group=='Ááấ' else 'Depth '+num(-b) if group=='ĄŖg' else '+'+num(t-ref)+'  /  −'+num(-b))
            art+=text(cx,439,label,'middle')
            if c in 'ÁáấŖ':
                from fontTools.pens.recordingPen import RecordingPen
                from fontTools.pens.boundsPen import BoundsPen
                pen=RecordingPen()
                font.draw_glyph_with_pen(font.get_nominal_glyph(ord(c)),pen)
                probe=BoundsPen(None)
                intervals=[]
                for op,args in pen.value:
                    getattr(probe,op)(*args)
                    if op=='closePath':
                        intervals.append(probe.bounds[1::2])
                        probe=BoundsPen(None)
                high=None
                gaps=[]
                for low,top in sorted(intervals):
                    if high is not None and low>high+.1:
                        gaps.append(num(low-high))
                        art+=span(*pos((a-46,high)),*pos((a-46,low)))
                    high=top if high is None else max(top,high)
                art+=text(cx,473,'Gap  '+' / '.join(gaps),'middle')
            elif c in 'Ąg':
                art+=text(cx,473,'Joined' if c=='Ą' else 'Descender','middle')
        result+='<h3>'+caption+'</h3>'
        result+=frame(caption,art,495 if group!='[({' else 464,'extensions')
    return result


def cap_detail(font,c):
    group=[e for e in edges(font,c) if len(e)==4 and
           (min(x for x,y in e)>840 and min(y for x,y in e)>800 if c=='c'
            else min(x for x,y in e)>930 and max(y for x,y in e)<300)]
    pts=[p for edge in group for p in edge]
    x0,x1=min(x for x,y in pts),max(x for x,y in pts)
    y0,y1=min(y for x,y in pts),max(y for x,y in pts)
    z=min(340/(x1-x0),260/(y1-y0))
    project=mapped(230-(x0+x1)*z/2,165+(y0+y1)*z/2,z)
    body=trace(group,project,'edge',True)
    a,b=group[0][:2]
    d,e=group[-1][-2:]
    for i,(name,val) in enumerate([('Cubic segments',len(group)),('First handle',hypot(a[0]-b[0],a[1]-b[1])),
                                    ('Last handle',hypot(d[0]-e[0],d[1]-e[1])),('End-to-end chord',hypot(a[0]-e[0],a[1]-e[1]))]):
        body+=text(480,82+57*i,name)+text(955,82+57*i,num(val),'end')
    return frame('Regular · '+c+' terminal handles in outline order',body,330,'tip')


def diagonal(font):
    contour=list(edges(font,'N'))
    cap=bounds(font,'N')[3]
    posts=sorted(a[0] for a,b in (e for e in contour if len(e)==2) if abs(a[1]-b[1])>cap*.6)
    outer,L,R,right=posts
    w=(L-outer)/.99
    start=(L-.41*w,cap-.15*w)
    end=(R+.80*w,.605*w)
    dx=end[0]-start[0]
    dy=end[1]-start[1]
    k=.43*(R-L)
    def chord(t):
        return start[0]+dx*t,start[1]+dy*t
    def upper(t):
        x,y=chord(t)
        return x,y+k*t*(1-t)
    def lower(t):
        x,y=upper(t)
        slope=dy+k*(1-2*t)
        f=w*(1-.048*t*t*(3-2*t))/hypot(dx,slope)
        return x+f*slope,y-f*dx
    def plot(fn,pos,cls):
        seq=' '.join('%g,%g'%pos(fn(i/100)) for i in range(101))
        return f'<path class="{cls}" fill="none" d="M{seq}"/>'
    def draw(step,cx):
        z=.28
        x=cx-(outer+right)*z/2
        pos=mapped(x,490,z)
        out=''
        if step==1:
            for q in (L,R):
                out+=rule(*pos((q,0)),*pos((q,cap)))
            out+=span(*pos(start),*pos(end))+plot(upper,pos,'flat-end')
            out+=span(*pos(chord(.5)),*pos(upper(.5)))
            out+=text(cx,535,'Peak lift  '+num(k/4),'middle')
        elif step==2:
            out+=plot(upper,pos,'flat-end')+plot(lower,pos,'trace')
            for t in (.23,.45,.65,.82,.93):
                x0=L+(R-L)*t
                u=(x0-start[0])/dx
                out+=span(*pos(upper(u)),*pos(lower(u)))
            out+=text(cx,535,num(w)+' → '+num(w*.952)+' units','middle')
        else:
            out+=glyph(font,'N',x,490,z)
            for edge in contour:
                if len(edge)==4 and abs(edge[-1][0]-edge[0][0])>65:
                    out+=trace([edge],pos,'trace',True)
            out+=text(cx,535,'Post  '+num(L-outer),'middle')
        return out
    body=draw(1,250)+draw(2,750)+text(250,30,'01   Lift the chord','middle')+text(750,30,'02   Offset along the normal','middle')
    a=frame('Regular N · reference path before clipping at the joins',body,565,'construction-n')
    body=draw(3,250)
    for i,(label,value) in enumerate([('Cap height',cap),('Left inner edge L',L),('Right inner edge R',R),('Gap R − L',R-L),
                                     ('Chord start',start),('Chord end',end),('Peak on upper edge',upper(.5))]):
        body+=text(485,86+i*61,label)+text(973,86+i*61,
              ', '.join(map(num,value)) if isinstance(value,tuple) else num(value),'end')
    a+=frame('Regular N · final outline and reference coordinates',body,565,'construction-n')
    def pair(xy):
        return ', '.join(f'{v:.4f}' for v in xy)
    rows=[]
    for i,e in enumerate(contour,1):
        a0,*controls,last=e
        points=[pair(a0)]+([pair(v) for v in controls] or ['—','—'])+[pair(last)]
        rows.append(f'<tr><th scope="row">{i}</th>'+''.join(f'<td>{v}</td>' for v in points)+'</tr>')
    return a+('<details class="coordinates"><summary>Trace the finished N · all endpoints and control points</summary>'
              '<p>Regular, 2,000 units per em. Read each pair as x, y from the glyph origin on the baseline, with y increasing upwards. Start at the first point. For each row draw a cubic using its two handles to the endpoint, or a line for two dashes. Close the contour. Values are rounded to four decimal places.</p>'
              '<div class="scroll"><table><thead><tr><th>Step</th><th>Start</th><th>Handle 1</th><th>Handle 2</th><th>End</th></tr></thead><tbody>'+
              ''.join(rows)+'</tbody></table></div></details>')
