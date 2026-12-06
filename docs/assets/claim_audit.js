/* REVIEW-X fixed-cohort count audit. Mirrors claim_audit.py; independent runtime. */
const fields=['claim_id','claim','scope','source_version','rule','threshold','unit_id','block_id','match','examined','source_locator'];
const taskfields=['claim_id','unit_id','block_id','source_locator','task'];
// Unicode scalar order matches Python, rather than UTF-16 code unit order.
const cmp=(a,b)=>{const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];return x.length-y.length;};
function audit(rows){
 if(!rows.length)throw Error('Nonempty fixed eligible cohort required');
 const groups=new Map();
 rows.forEach((r,i)=>{if(fields.some(k=>typeof r[k]!=='string'||(k!=='threshold'&&!r[k].trim())))throw Error(`Row ${i+2}: missing or blank required field`);if(!['0','1','?'].includes(r.match)||!['0','1'].includes(r.examined)||r.examined==='0'&&r.match!=='?')throw Error(`Row ${i+2}: invalid code/examined`);if(!groups.has(r.claim_id))groups.set(r.claim_id,[]);groups.get(r.claim_id).push(r);});
 const cards=[],tasks=[];
 for(const [cid,rs] of [...groups].sort((a,b)=>cmp(a[0],b[0]))){
  const first=rs[0],n=rs.length,rule=first.rule;
  if(['claim','scope','source_version','rule','threshold'].some(k=>rs.some(r=>r[k]!==first[k]))||new Set(rs.map(r=>r.unit_id)).size!==n)throw Error(cid+': inconsistent claim or duplicate unit');
  let op,t;if(['absence','presence','majority'].includes(rule)){if(first.threshold!=='')throw Error('Automatic rule requires blank threshold');op=rule==='absence'?'le':'ge';t=rule==='absence'?0:rule==='presence'?1:Math.floor(n/2)+1;}else{if(!['ge','le'].includes(rule)||! /^(0|[1-9][0-9]*)$/.test(first.threshold))throw Error('Invalid rule/threshold');op=rule;t=Number(first.threshold);if(!Number.isSafeInteger(t)||t<0||t>n+1)throw Error('Threshold outside supported range 0..n+1');}
  let L=0,U=0;const loss=new Map();for(const r of rs){L+=Number(r.match==='1');U+=Number(r.match!=='0');loss.set(r.block_id,0);}
  const st=op==='ge'?(L>=t?'CERTIFIED_TRUE':U<t?'CERTIFIED_FALSE':'UNRESOLVED'):(U<=t?'CERTIFIED_TRUE':L>t?'CERTIFIED_FALSE':'UNRESOLVED');let rad='',crit=[],witness=[];
  if(st!=='UNRESOLVED'){const down=op==='ge'&&st==='CERTIFIED_TRUE'||op==='le'&&st==='CERTIFIED_FALSE';const need=down?(op==='ge'?L-t+1:L-t):(op==='ge'?t-U:t-U+1);for(const r of rs)loss.set(r.block_id,loss.get(r.block_id)+Number(r.match===(down?'1':'0')));crit=[...loss].filter(a=>a[1]>=need).map(a=>a[0]).sort(cmp);let total=0;for(const [g,v] of [...loss].sort((a,b)=>b[1]-a[1]||cmp(a[0],b[0]))){if(!v)break;witness.push(g);total+=v;if(total>=need){rad=witness.length;break;}}if(rad==='')witness=[];}
  for(const r of rs)if(r.match==='?')tasks.push({claim_id:cid,unit_id:r.unit_id,block_id:r.block_id,source_locator:r.source_locator,task:st==='UNRESOLVED'?(r.examined==='1'?'RECHECK_EXAMINED_AMBIGUITY':'CHECK_UNEXAMINED'):'NOT_REQUIRED_FOR_CURRENT_STATE'});
  const gap=rule==='absence'?({CERTIFIED_TRUE:'VERIFIED_GAP',CERTIFIED_FALSE:'REFUTED_GAP',UNRESOLVED:'UNRESOLVED_GAP'}[st]):'';
  cards.push({claim_id:cid,claim:first.claim,scope:first.scope,source_version:first.source_version,rule,threshold:t,units:n,blocks:loss.size,lower:L,upper:U,unknown:U-L,state:st,gap_state:gap,radius_status:st==='UNRESOLVED'?'NOT_APPLICABLE_UNRESOLVED':rad===''?'NO_LOSS_IN_DECLARED_FAMILY':'EXACT',withdrawal_radius:rad,critical_blocks_json:JSON.stringify(crit),loss_witness_json:JSON.stringify(witness),reporting_sentence:`Within the declared ${n}-unit fixed cohort, the match count is bounded by [${L}, ${U}]. The count ${op==='ge'?'>=':'<='} ${t} claim is ${st.toLowerCase().replaceAll('_',' ')}. Conditional on coding, scope and declared completion domains; not a search-completeness or quality certificate.`});
 }
 return {cards,tasks};
}
function parseCSV(text){
 const grid=[];let row=[],v='',quoted=false,closed=false; text=text.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n');
 for(let i=0;i<text.length;i++){let c=text[i];if(quoted){if(c==='"'){if(text[i+1]==='"'){v+='"';i++;}else{quoted=false;closed=true;}}else v+=c;continue;}if(c==='"'){if(v!==''||closed)throw Error('Invalid CSV quote');quoted=true;}else if(c===','){row.push(v);v='';closed=false;}else if(c==='\r'||c==='\n'){if(c==='\r'&&text[i+1]==='\n')i++;row.push(v);grid.push(row);row=[];v='';closed=false;}else{if(closed)throw Error('Invalid trailing character after quote');v+=c;}}
 if(quoted)throw Error('Unterminated CSV quote');if(row.length||v!==''||closed){row.push(v);grid.push(row);}if(!grid.length)throw Error('Empty CSV');const hdr=grid.shift();if(hdr.length!==fields.length||hdr.some((k,i)=>k!==fields[i]))throw Error('Invalid CSV header');return grid.map((r,i)=>{if(r.length!==hdr.length)throw Error(`Malformed CSV row ${i+2}`);return Object.fromEntries(hdr.map((k,j)=>[k,r[j]]));});
}
function csv(rows,headers){return [headers,...rows.map(r=>headers.map(k=>r[k]??''))].map(a=>a.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n')+'\r\n';}
if(typeof module!=='undefined')module.exports={audit,parseCSV,csv,fields,taskfields};
