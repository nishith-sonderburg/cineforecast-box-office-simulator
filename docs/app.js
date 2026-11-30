/* UI rendering, event handling and charts. */
"use strict";
const rootBundle=globalThis.CINE_MODEL, engine=globalThis.CineEngine;
let b=rootBundle;
const $=id=>document.getElementById(id);
const money=v=>(v<0?"−":"")+"$"+Math.abs(v).toLocaleString("en-US",{maximumFractionDigits:1})+"M";
const pct=v=>v.toLocaleString("en-US",{maximumFractionDigits:1})+"%";
const months=["January","February","March","April","May","June","July","August","September","October","November","December"];
const presets={
  custom:{budget:100,marketing:45,genre:"Action",month:7,year:2023,franchise:1,share:50},
  tentpole:{budget:200,marketing:100,genre:"Action",month:7,year:2023,franchise:1,share:50},
  horror:{budget:12,marketing:10,genre:"Horror",month:10,year:2023,franchise:0,share:50},
  drama:{budget:45,marketing:25,genre:"Drama",month:11,year:2023,franchise:0,share:50}
};
function el(tag,value,cls){
  const e=document.createElement(tag);
  if(value!==undefined)e.textContent=value;
  if(cls)e.className=cls;
  return e;
}
function option(value,label){const e=el("option",label);e.value=value;return e;}
function text(id,value){$(id).textContent=value;}
function signed(id,value,format){text(id,format(value));$(id).classList.toggle("positive",value>=0);$(id).classList.toggle("negative",value<0);}
function inputs(){return {budget:+$("budget").value,marketing:+$("marketing").value,genre:$("genre").value,month:+$("month").value,year:$("year").value===""?NaN:+$("year").value,franchise:+$("franchise").value,share:+$("share").value/100};}
function setPreset(name){Object.entries(presets[name]||presets.custom).forEach(([id,v])=>{$(id).value=v;});render();}
function drawRange(r){
  const max=Math.max(r.high,r.gross,r.breakEven,1)*1.08,x=v=>18+564*v/max;
  $("rangeChart").innerHTML='<svg viewBox="0 0 600 68" aria-hidden="true"><rect x="18" y="16" width="564" height="9" rx="4.5" fill="#323b46"/>'+
    '<rect x="'+x(r.low)+'" y="12" width="'+Math.max(1,x(r.high)-x(r.low))+'" height="17" rx="4" fill="#796d4e"/>'+
    '<line x1="'+x(r.breakEven)+'" x2="'+x(r.breakEven)+'" y1="5" y2="34" stroke="#a3b2c7" stroke-width="2" stroke-dasharray="3 3"/>'+
    '<circle cx="'+x(r.gross)+'" cy="20.5" r="7" fill="#e9c781" stroke="#191e25" stroke-width="2"/>'+
    '<text x="18" y="52" fill="#a7b0bc" font-size="12">$0M</text><text x="582" y="52" text-anchor="end" fill="#a7b0bc" font-size="12">'+money(max)+'</text></svg>';
  $("rangeChart").setAttribute("aria-label","Range "+money(r.low)+" to "+money(r.high)+"; forecast "+money(r.gross)+"; break-even "+money(r.breakEven));
}
function render(){
  const i=inputs();text("budgetValue",money(i.budget));text("marketingValue",money(i.marketing));text("shareValue",pct(i.share*100));
  try{
    const r=engine.simulate(b,i);$("inputError").hidden=true;
    text("gross",money(r.gross));text("rangeText","Residual-based scenario band: "+money(r.low)+" – "+money(r.high));
    text("breakEven",money(r.breakEven));signed("profit",r.profit,money);signed("roi",r.roi,pct);
    text("status",r.downside>=0?"ABOVE COST IN BAND":r.upside<0?"BELOW COST IN BAND":"MIXED EXPOSURE");
    $("status").className="pill "+(r.downside>=0?"good":r.upside<0?"bad":"");drawRange(r);
    const warnings=[];
    if(b.model.kind==="baseline")warnings.push("Budget-only baseline: genre, timing and IP do not affect gross.");
    if(i.budget<b.range.budgetMin||i.budget>b.range.budgetMax)warnings.push("Budget outside training range.");
    if(i.year>b.range.yearMax)warnings.push("Year after training period: temporal extrapolation.");
    text("warning",warnings.join(" ")||"Inputs inside observed budget and year ranges.");
    $("scenarios").replaceChildren(...[["Downside",r.low,r.downside],["Base case",r.gross,r.profit],["Upside",r.high,r.upside]].map(([name,gross,profit],index)=>{
      const c=el("article",undefined,"scenario-item"+(index===1?" base":""));
      c.append(el("small",name),el("strong",money(gross)),el("span",money(profit)+" balance",profit>=0?"positive":"negative"));return c;
    }));
  }catch(e){text("inputError",e.message);$("inputError").hidden=false;}
}
function ledger(){
  const q=$("search").value.trim().toLowerCase();
  const rows=b.holdout.filter(f=>f.title.toLowerCase().includes(q)).map(f=>{
    const tr=el("tr"), cell=el("td"), link=el("a",f.title+" ("+f.year+")");
    link.href=f.source_url;link.target="_blank";link.rel="noopener noreferrer";cell.append(link);
    tr.append(cell,el("td",money(f.actual)),el("td",money(f.predicted)),el("td",money(Math.abs(f.predicted-f.actual))));return tr;
  });
  if(!rows.length){const tr=el("tr"),td=el("td","No matching films.");td.colSpan=4;tr.append(td);rows.push(tr);}
  $("filmRows").replaceChildren(...rows);
}
function evidence(){
  text("sampleCount",b.counts.all+" films");text("sourceDate","Wikidata · "+b.provenance.retrieved_utc.slice(0,10));text("modelLabel",b.name.toUpperCase());
  const m=b.metrics;
  $("metrics").replaceChildren(...[["HOLDOUT MAE",money(m.mae),"Mean absolute error"],["HOLDOUT RMSE",money(m.rmse),"Penalizes large misses"],["HOLDOUT R²",m.r2.toFixed(3),"Can be negative"],["BAND COVERAGE",pct(b.interval.coverage*100),"Observed holdout coverage"]].map(([name,value,detail])=>{
    const c=el("article",undefined,"panel metric");c.append(el("p",name),el("strong",value),el("small",detail));return c;
  }));
  $("modelRows").replaceChildren(...b.comparison.map(row=>{
    const tr=el("tr",undefined,row.selected?"selected":"");tr.append(el("td",row.name+(row.selected?" • selected":"")),el("td",money(row.validation.mae)),el("td",money(row.test.mae)));return tr;
  }));
  const films=b.holdout,max=Math.max(...films.flatMap(f=>[f.actual,f.predicted]),1),scale=n=>Math.log1p(n)/Math.log1p(max),x=n=>54+310*scale(n),y=n=>265-225*scale(n);
  const ns="http://www.w3.org/2000/svg",svg=document.createElementNS(ns,"svg");svg.setAttribute("viewBox","0 0 390 305");svg.setAttribute("role","img");svg.setAttribute("aria-label","Actual and predicted worldwide gross on logarithmic axes");
  function shape(tag,attrs,value){const s=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>s.setAttribute(k,String(v)));if(value)s.textContent=value;svg.append(s);return s;}
  [10,100,1000].filter(n=>n<=max).forEach(n=>{
    shape("line",{x1:x(n),x2:x(n),y1:40,y2:265,stroke:"#323b46"});shape("line",{x1:54,x2:364,y1:y(n),y2:y(n),stroke:"#323b46"});
    shape("text",{x:x(n),y:282,fill:"#a7b0bc","font-size":10,"text-anchor":"middle"},String(n));shape("text",{x:47,y:y(n)+3,fill:"#a7b0bc","font-size":10,"text-anchor":"end"},String(n));
  });
  shape("line",{x1:54,x2:364,y1:265,y2:40,stroke:"#a3b2c7","stroke-dasharray":"5 5"});
  films.forEach(f=>{const c=shape("circle",{cx:x(f.actual),cy:y(f.predicted),r:5,fill:"#e9c781",opacity:.8});const title=document.createElementNS(ns,"title");title.textContent=f.title+": actual "+money(f.actual)+", predicted "+money(f.predicted);c.append(title);});
  shape("text",{x:209,y:300,fill:"#a7b0bc","font-size":11,"text-anchor":"middle"},"Actual gross (USD millions)");
  shape("text",{x:12,y:155,fill:"#a7b0bc","font-size":11,transform:"rotate(-90 12 155)","text-anchor":"middle"},"Predicted gross (USD millions)");
  $("scatter").replaceChildren(svg);ledger();
}
b.genres.forEach(g=>$("genre").append(option(g,g)));months.forEach((name,i)=>$("month").append(option(i+1,name)));
$("modelChoice").addEventListener("change",e=>{
  b=e.target.value==="winner"?rootBundle:{...rootBundle,...rootBundle[e.target.value]};
  text("modelHelp",b.model.kind==="baseline"?"Budget-only model. Choose ridge to explore genre, timing and IP.":"Ridge includes budget, genre, timing and IP; exploratory if not the validation winner.");
  render();evidence();
});
text("modelHelp",b.model.kind==="baseline"?"Budget-only model. Choose ridge to explore genre, timing and IP.":"Ridge includes budget, genre, timing and IP.");
$("preset").addEventListener("change",e=>setPreset(e.target.value));
$("filmForm").addEventListener("submit",e=>{e.preventDefault();render();});
["budget","marketing","genre","month","year","franchise","share"].forEach(id=>$(id).addEventListener("input",()=>{$("preset").value="custom";render();}));
$("reset").addEventListener("click",()=>{$("preset").value="custom";setPreset("custom");});
$("search").addEventListener("input",ledger);setPreset("custom");evidence();
