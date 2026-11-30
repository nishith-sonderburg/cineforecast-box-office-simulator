/* Numerical inference; no network or DOM dependencies. */
(function(root,factory){
  const api=factory();
  if(typeof module==="object"&&module.exports) module.exports=api;
  else root.CineEngine=api;
})(globalThis,function(){
  "use strict";
  function valid(n,name,min,max){
    if(!Number.isFinite(n)||n<min||n>max) throw new RangeError(name+" must be between "+min+" and "+max);
    return n;
  }
  function predict(b,i){
    valid(i.budget,"Budget",0.1,1000); valid(i.year,"Year",2000,2035); valid(i.month,"Month",1,12);
    if(!Number.isInteger(i.year)||!Number.isInteger(i.month)||!b.genres.includes(i.genre)||![0,1].includes(i.franchise)) throw new RangeError("Invalid release details.");
    const m=b.model;
    if(m.kind==="baseline") return i.budget*m.ratio;
    const angle=2*Math.PI*(i.month-1)/12;
    const x=[Math.log1p(i.budget),(i.year-2000)/10,Math.sin(angle),Math.cos(angle),i.franchise,...b.genres.map(g=>Number(g===i.genre))];
    return Math.max(0,Math.expm1(x.reduce((s,v,k)=>s+(v-m.mean[k])/m.scale[k]*m.weights[k],m.intercept)));
  }
  function simulate(b,i){
    valid(i.marketing,"Marketing",0,1000);valid(i.share,"Gross share",.01,1);
    const gross=predict(b,i),low=Math.max(0,Math.expm1(Math.log1p(gross)+b.interval.low)),high=Math.max(0,Math.expm1(Math.log1p(gross)+b.interval.high));
    const cost=i.budget+i.marketing,profit=gross*i.share-cost;
    return {gross,low,high,cost,profit,breakEven:cost/i.share,roi:profit/cost*100,downside:low*i.share-cost,upside:high*i.share-cost};
  }
  return {predict,simulate};
});
