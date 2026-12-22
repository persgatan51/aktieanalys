// Skriver experternas algoritmer från rules.js till app/algoritmer.json, så att notiserna använder samma regler som appen
const fs=require('fs'),p=require('path');const EXP=new Function(fs.readFileSync(p.join(__dirname,'../rules.js'),'utf8')+';return EXP')();
fs.writeFileSync(p.join(__dirname,'app/algoritmer.json'),JSON.stringify(EXP.map(({id,name,rules,min,rank,top,mks,exS,exI,inv})=>({id,name,rules,min,rank,top,mks,exS,exI,inv}))));
