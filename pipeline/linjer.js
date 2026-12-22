// Små kurslinjer till listorna: varje akties senaste 14 veckokurser, omräknade till 0-99. Läser app/detail-*.json, skriver app/linjer.json
const fs=require('fs'),p=require('path'),A=p.join(__dirname,'app/'),ut={};
for(const f of fs.readdirSync(A).filter(f=>/^detail-(large|mid|small|fn)\.json$/.test(f)))for(const d of JSON.parse(fs.readFileSync(A+f))){
  const v=(d.p||[]).slice(-14);if(v.length<6||v.some(x=>!(x>0)))continue;const a=Math.min(...v),b=Math.max(...v);ut[d.s]=v.map(x=>b>a?Math.round((x-a)/(b-a)*99):50)}
fs.writeFileSync(A+'linjer.json',JSON.stringify(ut));console.log('linjer',Object.keys(ut).length);
