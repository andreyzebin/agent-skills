#!/usr/bin/env python3
"""Draw Habr snapshot curves with dated edit markers in a standalone HTML file."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re

SERIES = {
    "Начали читать": "started", "1/4 текста": "quarter", "Середина текста": "middle",
    "3/4 текста": "three_quarters", "Дочтения": "finished",
}


def number(value):
    text = str(value).replace(",", ".").replace(" ", "")
    match = re.fullmatch(r"(\d+(?:\.\d+)?)([KКMМ%]?)", text, re.I)
    if not match:
        raise ValueError(f"Unsupported metric value: {value!r}")
    magnitude = {"": 1, "K": 1000, "К": 1000, "M": 1000000, "М": 1000000, "%": 1}
    return float(match[1]) * magnitude[match[2].upper()]


def timestamp(value):
    result = datetime.fromisoformat(value)
    if result.utcoffset() is None:
        raise ValueError(f"Timestamp needs a timezone: {value!r}")
    return result.timestamp() * 1000


def create(paths, edits_path):
    points = []
    seen = set()
    article_id = None
    for path in paths:
        data = json.loads(path.read_text())
        if article_id is None:
            article_id = data["id"]
        if data["id"] != article_id:
            raise ValueError("Snapshots belong to different Habr articles")
        time = timestamp(data["timestamp"])
        if time in seen:
            raise ValueError(f"Duplicate measurement time: {data['timestamp']}")
        seen.add(time)
        point = {"time": time, "label": data["timestamp"]}
        if "views" in data:
            point["views"] = number(data["views"])
            point["views_label"] = data["views"]
        if data.get("funnel") and data.get("funnel_mode") != "Дочтения":
            raise ValueError("Use Дочтения snapshots for the reading-depth curves")
        for source, key in SERIES.items():
            if source in data.get("funnel", {}):
                point[key] = number(data["funnel"][source])
                if not 0 <= point[key] <= 100:
                    raise ValueError(f"Reading depth out of range: {point[key]}")
        points.append(point)
    if len(points) < 2:
        raise ValueError("At least two timestamped snapshots are required")
    if sum("views" in p for p in points) < 2 or sum("finished" in p for p in points) < 2:
        raise ValueError("Need at least two snapshots with views and two with reading completion")
    edits = json.loads(edits_path.read_text()) if edits_path else []
    return {"points": sorted(points, key=lambda p: p["time"]),
            "edits": sorted([{"time": timestamp(e["timestamp"]), "label": e["label"]} for e in edits],
                            key=lambda e: e["time"]),
            "id": article_id}


PAGE = """<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Статистика Хабра</title>
<style>body{font:16px system-ui;margin:2rem auto;max-width:1050px;padding:0 1rem;color:#15243a}
canvas{width:100%;height:340px;border:1px solid #d7ddea}table{border-collapse:collapse;width:100%}
td,th{padding:.5rem;border-bottom:1px solid #d7ddea;text-align:left}h2{margin-top:2rem}</style>
<h1>Статистика статьи на Хабре</h1>
<p id="article"></p>
<h2>Просмотры</h2>
<p>Линейная шкала. Подписи вида 1K округлены Хабром.</p>
<canvas id="views" aria-label="Просмотры по времени"></canvas>
<h2>Глубина чтения</h2>
<p>Логарифмическая шкала. Пустой кружок на нижней линии обозначает 0%. Пунктиром отмечены правки.</p>
<canvas id="depth" aria-label="Глубина чтения по времени"></canvas>
<h2>Замеры</h2>
<table><thead><tr id="cols"></tr></thead><tbody id="rows"></tbody></table>
<h2>Правки</h2>
<ol id="edits"></ol>
<script>
const data = DATA;
const names = {'views':'Просмотры','started':'Начали читать','quarter':'1/4 текста',
  'middle':'Середина текста','three_quarters':'3/4 текста','finished':'Дочитали'};
const colors = ['#215ca1','#9a4623','#16735b','#7650a6','#af2e62'];
const date = new Intl.DateTimeFormat('ru-RU',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'});
const log = v=>Math.log10(v);
const minTime = Math.min(data.points[0].time,...data.edits.map(e=>e.time));
const maxTime = Math.max(data.points.at(-1).time,...data.edits.map(e=>e.time));

function draw(canvas, keys, ticks, low, high, scale){
  const {width,height}=canvas.getBoundingClientRect();
  const dpr=window.devicePixelRatio||1;
  canvas.width=Math.round(width*dpr); canvas.height=Math.round(height*dpr);
  const c=canvas.getContext('2d'); c.scale(dpr,dpr);
  const plot={l:58,r:width-24,t:42,b:height-42};
  const x=t=>plot.l+(t-minTime)/(maxTime-minTime)*(plot.r-plot.l);
  const y=v=>plot.b-(scale(v)-low)/(high-low)*(plot.b-plot.t);
  c.font='12px system-ui'; c.fillStyle='#415475';
  for(const [value,label] of ticks){
    c.strokeStyle='#d7ddea'; c.beginPath(); c.moveTo(plot.l,y(value)); c.lineTo(plot.r,y(value)); c.stroke();
    c.fillText(label,4,y(value)+4);
  }
  for(let i=0;i<4;i++){
    const time=minTime+(maxTime-minTime)*i/3;
    c.fillText(date.format(time),Math.max(0,Math.min(width-101,x(time)-30)),height-17);
  }
  for(const [i,event] of data.edits.entries()){
    c.setLineDash([4,4]);c.strokeStyle='#7b879a';c.beginPath();c.moveTo(x(event.time),plot.t);
    c.lineTo(x(event.time),plot.b);c.stroke();c.setLineDash([]);c.fillText(String(i+1),x(event.time)+2,plot.t+12);
  }
  let legendX=plot.l, legendY=16;
  keys.forEach((key,i)=>{
    const color=colors[i];
    c.fillStyle=color; c.strokeStyle=color;
    const size=c.measureText(names[key]).width+20;
    if(legendX+size>plot.r){legendX=plot.l;legendY+=14;}
    c.fillText(names[key],legendX,legendY);legendX+=size;
    c.beginPath();
    let previous=false;
    for(const p of data.points){
      if(p[key]==null){previous=false;continue;}
      const value=key==='views'?p[key]:Math.max(p[key],ticks[0][0]);
      if(previous)c.lineTo(x(p.time),y(value));else c.moveTo(x(p.time),y(value));
      previous=true;
    }
    c.lineWidth=2;c.stroke();
    for(const p of data.points){
      if(p[key]==null)continue;
      const value=key==='views'?p[key]:Math.max(p[key],ticks[0][0]);
      c.beginPath();c.arc(x(p.time),y(value),3.5,0,Math.PI*2);
      if(key!=='views'&&p[key]===0){c.fillStyle='white';c.fill();c.stroke();c.fillStyle=color;}else c.fill();
    }
    c.lineWidth=1;
  });
}
function render(){
  const vmax=Math.max(1,...data.points.map(p=>p.views||0));
  const ticks=Array.from({length:5},(_,i)=>[vmax*i/4,String(Math.round(vmax*i/4))]);
  draw(document.querySelector('#views'),['views'],ticks,0,vmax,v=>v);
  const values=data.points.flatMap(p=>Object.keys(names).slice(1).map(k=>p[k]).filter(v=>v>0));
  const floor=Math.min(0.1,...values);
  const depthTicks=[...new Set([floor,0.1,1,10,100])].map(v=>[v,v+'%']);
  draw(document.querySelector('#depth'),Object.keys(names).slice(1),depthTicks,log(floor),2,log);
}
document.querySelector('#article').textContent='Публикация '+data.id;
for(const label of ['Время',...Object.values(names)]){
  const th=document.createElement('th');th.textContent=label;document.querySelector('#cols').append(th);
}
for(const p of data.points){
  const row=document.createElement('tr');
  for(const key of ['label',...Object.keys(names)]){
    const td=document.createElement('td');
    td.textContent=key==='views'?(p.views_label??'—'):(key==='label'?p.label:(p[key]==null?'—':p[key]+'%'));row.append(td);
  }
  document.querySelector('#rows').append(row);
}
for(const e of data.edits){
  const li=document.createElement('li');li.textContent=date.format(e.time)+' — '+e.label;
  document.querySelector('#edits').append(li);
}
window.addEventListener('resize',render);render();
</script></html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshots", nargs="+", type=Path)
    parser.add_argument("--edits", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        data = create(args.snapshots, args.edits)
        with args.output.open("x") as handle:
            payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
            handle.write(PAGE.replace("const data = DATA;", f"const data = {payload};"))
        print(f"{args.output.resolve()}: {len(data['points'])} snapshots and {len(data['edits'])} edits")
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"ERROR: {error}\n")


if __name__ == "__main__":
    main()
