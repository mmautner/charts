"""Interactive version of us-rail-recovery, rendered from data/ alone.
usage (from the post folder): python charts/interactive.py [folder]
Writes output/us-rail-recovery-interactive.html, a page that works on its own. With a folder, also writes just the figure there
as us-rail-recovery.html, to embed in another page.
The lines are drawn here, so the chart shows without JavaScript; the script adds picking the 2 lines to compare.
Either menu changes its line. Pointing at a line previews it as the second; a click or tap keeps it there."""
import json, sys
from pathlib import Path
import pandas as pd

POST = Path(__file__).resolve().parent.parent
d = pd.read_csv(POST / "data" / "peers.csv", parse_dates=["date"])
t = d.pivot(index="date", columns="system", values="pct_of_2019")
assert t.notna().all().all()
names = sorted(t.columns, key=str.lower)
W, H, L, R, T, B, YMAX = 400, 430, 38, 112, 12, 26, 112
n = len(t)
x = lambda i: L + i / (n - 1) * (W - L - R)
y = lambda v: T + (1 - v / YMAX) * (H - T - B)
first = (t.index[0].year, t.index[0].month - 1)
at = lambda when: (when.year - first[0]) * 12 + when.month - 1 - first[1]

svg = []
for v in (0, 25, 50, 75, 100):
    svg.append(f'<line class="rr-grid" x1="{L}" x2="{W-R}" y1="{y(v):.1f}" y2="{y(v):.1f}"/><text x="{L-6}" y="{y(v)+4:.1f}" text-anchor="end">{v}{"%" if v else ""}</text>')
for yr in range(2020, t.index[-1].year + 1):
    svg.append(f'<text x="{x(at(pd.Timestamp(yr, 1, 1))):.1f}" y="{H-8}" text-anchor="middle">{yr if yr % 2 == 0 else ""}</text>')
e = x(at(pd.Timestamp("2024-09-01")) + 20 / 30)
svg.append(f'<g id="rr-event"><line class="rr-event" x1="{e:.1f}" x2="{e:.1f}" y1="{y(100):.1f}" y2="{y(0):.1f}"/>'
           f'<text class="rr-note" x="{e-5:.1f}" y="{y(8):.1f}" text-anchor="end">Caltrain’s electric</text><text class="rr-note" x="{e-5:.1f}" y="{y(8)+14:.1f}" text-anchor="end">service begins</text></g>')
order = [s for s in names if s not in ("BART", "Caltrain")] + ["BART", "Caltrain"]     # drawn last, on top
for s in order:
    path = "M" + "L".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(t[s]))
    cls = {"Caltrain": "rr-line rr-a", "BART": "rr-line rr-b"}.get(s, "rr-line")
    svg.append(f'<path class="{cls}" data-i="{names.index(s)}" d="{path}"/>')
end = {s: t[s].iloc[-1] for s in ("Caltrain", "BART")}
svg.append(f'<line class="rr-cursor" id="rr-cursor" y1="{y(YMAX):.1f}" y2="{y(0):.1f}" visibility="hidden"/><circle class="rr-dot rr-dot-b" id="rr-dot-b" r="4.5" visibility="hidden"/><circle class="rr-dot rr-dot-a" id="rr-dot-a" r="4.5" visibility="hidden"/>')
for s, i in (("Caltrain", "rr-lab-a"), ("BART", "rr-lab-b")):
    svg.append(f'<text class="rr-lab" id="{i}" x="{W-R+7}" y="{y(end[s])+5:.1f}">{s} {end[s]:.0f}%</text>')

data = dict(names=names, start=list(first), v=[[round(float(v), 1) for v in t[s]] for s in names],
            g=[W, H, L, R, T, B, YMAX], cal=names.index("Caltrain"), bart=names.index("BART"))
last = t.index[-1]
options = lambda chosen: "".join(f'<option value="{i}"{" selected" if s == chosen else ""}>{s}</option>' for i, s in enumerate(names))
FIGURE = """<figure id="rr" markdown="0">
<style>
#rr{margin:2em auto;max-width:600px;color:var(--text,#1c1c1c);font-family:var(--font-sans,sans-serif)}
#rr .rr-title{font-family:var(--font-serif,serif);font-size:24px;line-height:1.2;margin:0 0 6px;color:var(--text,#1c1c1c)}
#rr .rr-sub{font-size:15px;line-height:1.45;margin:0 0 12px;color:var(--text-2,#56514a)}
#rr .rr-picks{display:grid;grid-template-columns:1fr 1fr;gap:8px 12px}
#rr .rr-pick{display:flex;align-items:center;gap:8px;min-width:0}
#rr .rr-key{flex:none;width:18px;height:4px;border-radius:2px}
#rr .rr-key-a{background:var(--accent,#b5763c)}
#rr .rr-key-b{background:var(--text,#1c1c1c)}
#rr select{flex:1;min-width:0;width:100%;font:inherit;font-size:16px;min-height:44px;padding:0 8px;text-overflow:ellipsis;color:var(--text,#1c1c1c);background:var(--surface,#eeeae4);border:1px solid var(--text-3,#8a847b);border-radius:9px}
#rr .rr-reset{font:inherit;font-size:14px;min-height:44px;padding:0;color:var(--text-2,#56514a);background:none;border:0;text-decoration:underline;cursor:pointer}
#rr .rr-reset[hidden]{display:block;visibility:hidden}
@media(max-width:480px){#rr .rr-picks{grid-template-columns:1fr}}
#rr .rr-readout{font-size:15px;line-height:1.45;min-height:2.9em;margin:10px 0 4px;color:var(--text,#1c1c1c);font-variant-numeric:tabular-nums}
#rr svg{width:100%;height:auto;display:block;touch-action:pan-y;cursor:crosshair;-webkit-user-select:none;user-select:none}
#rr svg text{font-family:var(--font-sans,sans-serif);font-size:12px;fill:var(--text-2,#56514a)}
#rr .rr-grid{stroke:var(--hairline,#dedad0);stroke-width:1}
#rr .rr-event{stroke:var(--text-3,#8a847b);stroke-width:1;stroke-dasharray:4 3}
#rr .rr-line{fill:none;stroke:var(--text-3,#8a847b);stroke-opacity:.38;stroke-width:1;stroke-linejoin:round}
#rr .rr-a{stroke:var(--accent,#b5763c);stroke-opacity:1;stroke-width:3.5}
#rr .rr-b{stroke:var(--text,#1c1c1c);stroke-opacity:1;stroke-width:2.8}
#rr .rr-cursor{stroke:var(--text-3,#8a847b);stroke-width:1}
#rr .rr-dot{stroke:var(--bg,#f9f7f2);stroke-width:1.5}
#rr .rr-dot-a{fill:var(--accent,#b5763c)}
#rr .rr-dot-b{fill:var(--text,#1c1c1c)}
#rr svg .rr-note{font-size:11.5px;paint-order:stroke;stroke:var(--bg,#f9f7f2);stroke-width:3px}
#rr svg .rr-lab{font-size:14px;fill:var(--text,#1c1c1c)}
@media(max-width:480px){#rr .rr-readout{min-height:5.8em}}
#rr figcaption{font-size:13px;line-height:1.45;color:var(--text-2,#56514a);margin-top:8px}
</style>
<p class="rr-title">US rail ridership since the pandemic, as a share of 2019</p>
<p class="rr-sub">Trips over the previous 12 months on each commuter railroad and subway system, as a percentage of its trips in 2019</p>
<div class="rr-picks"><div class="rr-pick"><span class="rr-key rr-key-a"></span><select id="rr-select-a" autocomplete="off" aria-label="First rail system, thick colored line">@OPTA@</select></div><div class="rr-pick"><span class="rr-key rr-key-b"></span><select id="rr-select-b" autocomplete="off" aria-label="Second rail system, dark line">@OPTB@</select></div></div>
<div class="rr-readout" id="rr-readout" role="status">In the year to @LAST@: Caltrain @CAL@% of 2019 trips, BART @BART@%. Pick any 2 systems above, or tap a line.</div>
<svg id="rr-svg" viewBox="0 0 @W@ @H@" role="img" aria-label="Line chart of trips in the past 12 months as a share of 2019 for @N@ US rail systems. Caltrain was at @C24@% and BART at @B24@% in June 2024; by @LAST@ Caltrain was at @CAL@% and BART at @BART@%.">@SVG@</svg>
<button type="button" class="rr-reset" id="rr-reset" hidden>Back to Caltrain and BART</button>
<figcaption>Source: Federal Transit Administration, National Transit Database, through @LAST@. The @N@ commuter rail and subway systems with 4 million or more trips in 2019. Many agencies estimate trips from sampled counts, and the latest year is not final. Caltrain\u2019s own count, from ticket sales, is lower: 67% of pre-pandemic trips in the year to June 2026, against 80% here.</figcaption>
<script>
(function(){
var D=@DATA@;
var W=D.g[0],H=D.g[1],L=D.g[2],R=D.g[3],T=D.g[4],B=D.g[5],YM=D.g[6],N=D.v[0].length;
var MONTHS=["January","February","March","April","May","June","July","August","September","October","November","December"];
function id(s){return document.getElementById(s);}
var svg=id("rr-svg"),selA=id("rr-select-a"),selB=id("rr-select-b"),out=id("rr-readout"),reset=id("rr-reset"),ev0=id("rr-event");
var cursor=id("rr-cursor"),dotA=id("rr-dot-a"),dotB=id("rr-dot-b"),labA=id("rr-lab-a"),labB=id("rr-lab-b");
var lines=[].slice.call(svg.querySelectorAll(".rr-line")),byI={};
lines.forEach(function(p){byI[p.getAttribute("data-i")]=p;});
/* The 2 systems being compared: a is the thick colored line, b the dark one. */
var a=D.cal,b=D.bart;
function x(i){return L+i/(N-1)*(W-L-R);}
function y(v){return T+(1-v/YM)*(H-T-B);}
function month(i){var m=D.start[1]+i;return MONTHS[m%12]+" "+(D.start[0]+Math.floor(m/12));}
function pct(s,i){return Math.round(D.v[s][i])+"%";}
/* Split a long name such as "Metrolink (Los Angeles)" over 2 lines so it fits beside the chart. */
function split(s){
  var name=D.names[s],cut=name.indexOf(" ("),parts,k;
  if(cut>0&&!(name.length-cut-1>13))parts=[name.slice(0,cut),name.slice(cut+1)];
  else{
    /* Too long for the margin: leave off the place, which the sentence above the chart still gives. */
    if(cut>0)name=name.slice(0,cut);
    k=name.lastIndexOf(" ");
    parts=name.length>11&&k>0?[name.slice(0,k),name.slice(k+1)]:[name];
  }
  parts[parts.length-1]+=" "+pct(s,N-1);
  return parts;
}
function write(lab,parts,top){
  while(lab.firstChild)lab.removeChild(lab.firstChild);
  parts.forEach(function(p,k){
    var t=document.createElementNS("http://www.w3.org/2000/svg","tspan");
    t.setAttribute("x",W-R+7);t.setAttribute("y",(top+15*k).toFixed(1));
    t.style.fontSize=parts.length>1||p.length>13?"12.5px":"";
    t.textContent=p;lab.appendChild(t);
  });
}
/* Both end labels, pushed apart evenly when the lines end close together. */
function labels(p,q){
  var P=split(p),Q=split(q),hp=15*(P.length-1),hq=15*(Q.length-1);
  var tp=y(D.v[p][N-1])-hp/2+5,tq=y(D.v[q][N-1])-hq/2+5,up=D.v[p][N-1]>=D.v[q][N-1];
  var gap=up?tp+hp+19-tq:tq+hq+19-tp;
  if(gap>0){if(up){tp-=gap/2;tq+=gap/2;}else{tq-=gap/2;tp+=gap/2;}}
  var over=14-Math.min(tp,tq);
  if(over>0){tp+=over;tq+=over;}
  write(labA,P,tp);write(labB,Q,tq);
}
function show(p,q,i){
  lines.forEach(function(l){l.classList.remove("rr-a","rr-b");});
  byI[q].classList.add("rr-b");byI[p].classList.add("rr-a");
  svg.insertBefore(byI[q],cursor);svg.insertBefore(byI[p],cursor);
  ev0.setAttribute("visibility",p===D.cal||q===D.cal?"visible":"hidden");
  labels(p,q);
  var hover=i!=null,k=hover?i:N-1;
  [cursor,dotA,dotB].forEach(function(e){e.setAttribute("visibility",hover?"visible":"hidden");});
  if(hover){
    cursor.setAttribute("x1",x(k));cursor.setAttribute("x2",x(k));
    dotA.setAttribute("cx",x(k));dotA.setAttribute("cy",y(D.v[p][k]));
    dotB.setAttribute("cx",x(k));dotB.setAttribute("cy",y(D.v[q][k]));
  }
  out.textContent="In the year to "+month(k)+": "+D.names[p]+" "+pct(p,k)+" of 2019 trips, "+D.names[q]+" "+pct(q,k)+".";
}
function dist(px,py,ax,ay,bx,by){
  var dx=bx-ax,dy=by-ay,t=((px-ax)*dx+(py-ay)*dy)/(dx*dx+dy*dy);
  t=Math.max(0,Math.min(1,t));dx=px-ax-t*dx;dy=py-ay-t*dy;return Math.sqrt(dx*dx+dy*dy);
}
/* The line nearest the pointer, looking a few months either way because lines are steep in 2020. */
function nearest(ev){
  var r=svg.getBoundingClientRect(),px=(ev.clientX-r.left)*W/r.width,py=(ev.clientY-r.top)*H/r.height;
  if(px>W-R+12||px>W||py>H-B+8)return null;
  var i=Math.max(0,Math.min(N-1,Math.round((px-L)/(W-L-R)*(N-1)))),best=null,bd=28;
  for(var s=0;s!==D.v.length;s++){
    for(var k=Math.max(0,i-3);k!==Math.min(N-1,i+3);k++){
      var q=dist(px,py,x(k),y(D.v[s][k]),x(k+1),y(D.v[s][k+1]));
      if(bd>q){bd=q;best=s;}
    }
  }
  return best===null?null:{s:best,i:i};
}
function rest(){
  selA.value=String(a);selB.value=String(b);
  reset.hidden=a===D.cal&&b===D.bart;
  show(a,b,null);
}
/* Pointing at either chosen line reads both; pointing at any other previews it as the second line. */
function over(h){show(a,h.s===a?b:h.s,h.i);}
svg.addEventListener("pointermove",function(ev){var h=nearest(ev);if(h)over(h);else show(a,b,null);});
svg.addEventListener("pointerleave",function(ev){if(ev.pointerType==="mouse")show(a,b,null);});
svg.addEventListener("click",function(ev){
  var h=nearest(ev);if(!h)return;
  if(h.s!==a)b=h.s;
  rest();over(h);
});
/* Choosing the system the other menu already has swaps the 2. */
selA.addEventListener("change",function(){var n=+selA.value;if(n===b)b=a;a=n;rest();});
selB.addEventListener("change",function(){var n=+selB.value;if(n===a)a=b;b=n;rest();});
/* A browser can put back an earlier menu choice after a reload. Set the menus to match what is drawn. */
function sync(){selA.value=String(a);selB.value=String(b);reset.hidden=a===D.cal&&b===D.bart;}
sync();window.addEventListener("pageshow",sync);
reset.addEventListener("click",function(){a=D.cal;b=D.bart;rest();selA.focus();});
})();
</script>
</figure>
"""
vals = {"OPTA": options("Caltrain"), "OPTB": options("BART"), "LAST": f"{last:%B %Y}", "CAL": f"{end['Caltrain']:.0f}", "BART": f"{end['BART']:.0f}", "W": W, "H": H, "N": len(names),
        "C24": f"{t.loc['2024-06-01', 'Caltrain']:.0f}", "B24": f"{t.loc['2024-06-01', 'BART']:.0f}", "SVG": "".join(svg),
        "DATA": json.dumps(data, separators=(",", ":"), ensure_ascii=False)}
html = FIGURE
for k, v in vals.items():
    html = html.replace(f"@{k}@", str(v))
assert "//" not in html.replace("http://www.w3.org", "")       # so the figure still works if a page is compressed to 1 line
out = POST / "output" / "us-rail-recovery-interactive.html"
out.write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
               '<title>US rail ridership since the pandemic</title><body style="background:#f9f7f2;margin:0;padding:0 22px">' + html + "</body></html>", "utf-8")
print("wrote", out.name, f"{len(html) / 1024:.0f} KB")
if len(sys.argv) > 1:
    inc = Path(sys.argv[1]) / "us-rail-recovery.html"
    inc.write_text(html, "utf-8")
    print("wrote", inc)
