const DAY=86400000;
export const SEGMENTS={
 Champions:{color:'#7054d6',action:'Reward loyalty and offer VIP access',detail:'High value, recent and frequent buyers.'},
 Loyal:{color:'#2c9b91',action:'Cross-sell complementary products',detail:'Consistent repeat customers.'},
 Promising:{color:'#4e8ed9',action:'Nurture with personalized bundles',detail:'Engaged buyers with growth potential.'},
 New:{color:'#dca349',action:'Send onboarding and second-order offers',detail:'Recent buyers with low purchase frequency.'},
 'At risk':{color:'#e17a58',action:'Run targeted win-back experiments',detail:'Previously valuable but inactive customers.'},
 Hibernating:{color:'#8b9bad',action:'Test low-cost reactivation',detail:'Low engagement and long inactivity.'}
};
export const PALETTE=['#7054d6','#2c9b91','#4e8ed9','#dca349','#e17a58','#8b9bad','#be6c9d','#8cb559'];
export const sum=(a,fn=x=>x)=>a.reduce((v,x)=>v+fn(x),0);
export const mean=a=>a.length?sum(a)/a.length:0;
export const iso=d=>new Date(d).toISOString().slice(0,10);
export function parseCSV(s){
 const rows=[]; let row=[],v='',quoted=false;
 for(let i=0;i<s.length;i++){const c=s[i];if(quoted){if(c==='"'&&s[i+1]==='"'){v+='"';i++}else if(c==='"'){quoted=false}else v+=c}
 else if(c==='"'&&v==='')quoted=true;else if(c===','){row.push(v);v=''}else if(c==='\n'||c==='\r'){if(c==='\r'&&s[i+1]==='\n')i++;row.push(v);if(row.some(x=>x.trim()))rows.push(row);row=[];v=''}else v+=c}
 if(quoted)throw Error('CSV contains an unclosed quoted field.');
 if(v||row.length){row.push(v);if(row.some(x=>x.trim()))rows.push(row)}
 return rows;
}
const norm=s=>s.toLowerCase().replace(/[^a-z0-9]/g,'');
export function ingest(csv){
 const raw=parseCSV(csv.replace(/^\uFEFF/,''));if(raw.length<2)throw Error('Upload a CSV with a header and at least one transaction.');
 const head=raw.shift().map(norm);
 const field=(...names)=>head.findIndex(h=>names.includes(h));
 const c=field('customerid','customer','clientid'),o=field('orderid','invoice','invoiceno','transactionid'),d=field('date','orderdate','invoicedate','transactiondate'),a=field('amount','revenue','sales','total','orderamount'),q=field('quantity','qty'),p=field('unitprice','price'),r=field('region','country','market'),cat=field('category','productcategory');
 if(c<0||o<0||d<0||(a<0&&(q<0||p<0)))throw Error('Required columns: customer_id, order_id, date, and amount (or quantity + unit_price).');
 const rows=[]; let invalid=0,nonpositive=0;
 for(const x of raw){
  let dt=(x[d]||'').trim(), date=Date.parse(/^\d{4}-\d{2}-\d{2}$/.test(dt)?dt+'T00:00:00Z':dt);
  const money=(a>=0?Number(x[a]):Number(x[q])*Number(x[p]));
  if(!x[c]?.trim()||!x[o]?.trim()||!Number.isFinite(date)||(/^\d{4}-\d{2}-\d{2}$/.test(dt)&&iso(date)!==dt)||!Number.isFinite(money)||(a>=0&&!x[a]?.trim())||(a<0&&(!x[q]?.trim()||!x[p]?.trim()))){invalid++;continue}
  if(money<=0){nonpositive++;continue}
  rows.push({customer:x[c].trim(),order:x[o].trim(),date:iso(date),amount:money,region:x[r]?.trim()||'Unspecified',category:x[cat]?.trim()||'Other'});
 }
 if(!rows.length)throw Error('No valid positive-value transactions remain after validation.');
 return{rows,quality:{raw:raw.length,valid:rows.length,invalid,nonpositive}};
}
function rng(seed){return()=>{seed=(seed*1664525+1013904223)>>>0;return seed/4294967296}}
export function demo(){
 const rand=rng(2027),rows=[],regions=['North','West','South','East'],categories=['Electronics','Fashion','Home & Living','Beauty','Grocery'];
 const personas=[[.23,9,1800,35],[.2,6,1150,70],[.18,4,540,130],[.14,2,430,30],[.14,7,1250,210],[.11,2,370,260]];
 let order=0;
 for(let i=0;i<1200;i++){let u=rand(),j=0;while(j<personas.length-1&&u>personas[j][0]){u-=personas[j][0];j++}const [,n,price,rec]=personas[j];
 const region=regions[Math.floor(rand()*regions.length)],customer='C'+String(10001+i),count=Math.max(1,Math.round(n*(.5+rand()))),end=Math.max(0,364-Math.floor(rec*(.2+.8*rand())));
 for(let k=0;k<count;k++){let day=Math.max(0,end-Math.floor(rand()*Math.min(180,end+1)));rows.push({customer,order:'O'+(++order),date:iso(Date.UTC(2026,0,1)+day*DAY),amount:Math.round(price*(.35+rand()*1.65)*100)/100,region,category:categories[Math.floor(rand()*categories.length)]})}
 }
 return{rows,quality:{raw:rows.length,valid:rows.length,invalid:0,nonpositive:0}};
}
export function aggregate(rows,asOf){
 const map=new Map();const ref=Date.parse(asOf+'T00:00:00Z')+DAY;
 for(const t of rows){let c=map.get(t.customer);if(!c){c={id:t.customer,last:t.date,orders:new Set(),monetary:0,region:t.region,regionTotals:new Map()};map.set(t.customer,c)}
 if(t.date>c.last)c.last=t.date;c.orders.add(t.order);c.monetary+=t.amount;c.regionTotals.set(t.region,(c.regionTotals.get(t.region)||0)+t.amount)}
 return [...map.values()].map(c=>({id:c.id,last:c.last,frequency:c.orders.size,monetary:c.monetary,recency:Math.max(0,Math.round((ref-Date.parse(c.last+'T00:00:00Z'))/DAY)),region:[...c.regionTotals].sort((a,b)=>b[1]-a[1])[0][0]}));
}
// Midrank percentile scores handle ties consistently; R is reversed.
function scores(customers,key,reverse=false){
 const sorted=customers.map(c=>c[key]).sort((a,b)=>a-b),m=new Map();
 for(let i=0;i<sorted.length;){let j=i+1;while(sorted[j]===sorted[i])j++;const pct=((i+j)/2)/sorted.length; m.set(sorted[i],Math.max(1,Math.min(5,1+Math.floor((reverse?1-pct:pct)*5))));i=j}
 return customers.map(c=>m.get(c[key]));
}
export function rfm(customers){
 if(!customers.length)return[];
 const r=scores(customers,'recency',true),f=scores(customers,'frequency'),m=scores(customers,'monetary');
 return customers.map((c,i)=>{const R=r[i],F=f[i],M=m[i];let segment;
 if(R>=4&&F>=4&&M>=4)segment='Champions';
 else if(R>=3&&F>=4)segment='Loyal';
 else if(R>=4&&F<=2)segment='New';
 else if(R<=2&&(F>=3||M>=4))segment='At risk';
 else if(R<=2)segment='Hibernating';else segment='Promising';
 return{...c,R,F,M,segment,score:''+R+F+M}});
}
const dist=(a,b)=>sum(a.map((x,i)=>(x-b[i])**2));
export function kmeans(customers,k=4){
 const base=rfm(customers);if(!base.length)return{customers:[],silhouette:null,iterations:0,meta:{}};
 const x=base.map(c=>[Math.log1p(c.recency),Math.log1p(c.frequency),Math.log1p(c.monetary)]);
 const mu=[0,1,2].map(i=>mean(x.map(a=>a[i]))),sd=mu.map((v,i)=>Math.sqrt(mean(x.map(a=>(a[i]-v)**2)))||1);
 const z=x.map(a=>a.map((v,i)=>(v-mu[i])/sd[i]));k=Math.max(1,Math.min(k,z.length,new Set(z.map(a=>a.join(','))).size));let centers=[z[0].slice()];
 while(centers.length<k){let far=z[0],best=-1;for(let a of z){const d=Math.min(...centers.map(c=>dist(a,c)));if(d>best){best=d;far=a}}centers.push(far.slice())}
 let labels=z.map(()=>-1),iterations=0;
 for(;iterations<60;iterations++){let next=z.map(a=>centers.reduce((best,c,i)=>dist(a,c)<dist(a,centers[best])?i:best,0));if(next.every((v,i)=>v===labels[i]))break;labels=next;
 centers=centers.map((c,i)=>{const members=z.filter((a,j)=>labels[j]===i);return members.length?[0,1,2].map(d=>mean(members.map(a=>a[d]))):c})}
 const meta={};let names=centers.map((_,i)=>{const group=base.filter((c,j)=>labels[j]===i);return {i,group,monetary:mean(group.map(c=>c.monetary)),recency:mean(group.map(c=>c.recency))}}).sort((a,b)=>b.monetary-a.monetary);
 names.forEach((g,j)=>{const name='Cluster '+(j+1);meta[name]={color:PALETTE[j],action:g.recency>mean(base.map(c=>c.recency))?'Test win-back offers':j===0?'Retain high-value customers':'Test personalized recommendations',detail:'Centroid: '+Math.round(g.recency)+' days · '+mean(g.group.map(c=>c.frequency)).toFixed(1)+' orders',i:g.i}});
 const out=base.map((c,i)=>({...c,segment:Object.keys(meta).find(key=>meta[key].i===labels[i])}));
 let silhouette=null;if(k>1&&z.length>k){const sample=Array.from({length:Math.min(240,z.length)},(_,i)=>Math.floor(i*z.length/Math.min(240,z.length)));const v=sample.map(i=>{const buckets=Array.from({length:k},()=>[]);for(const j of sample)if(i!==j)buckets[labels[j]].push(Math.sqrt(dist(z[i],z[j])));const own=buckets[labels[i]];if(!own.length)return 0;const a=mean(own),other=buckets.filter((b,g)=>g!==labels[i]&&b.length);if(!other.length)return 0;const b=Math.min(...other.map(mean));return Math.max(a,b)>0?(b-a)/Math.max(a,b):0});silhouette=mean(v)}
 return{customers:out,silhouette,iterations,meta};
}
export function summarize(customers){
 const orders=sum(customers,c=>c.frequency),revenue=sum(customers,c=>c.monetary);
 return{customers:customers.length,orders,revenue,aov:orders?revenue/orders:0,repeat:customers.length?customers.filter(c=>c.frequency>1).length/customers.length:0};
}
export function segmentStats(customers,meta){const map=new Map();for(const c of customers){if(!map.has(c.segment))map.set(c.segment,[]);map.get(c.segment).push(c)}return [...map].map(([name,group])=>({name,...summarize(group),recency:mean(group.map(c=>c.recency)),color:meta[name].color,action:meta[name].action,detail:meta[name].detail})).sort((a,b)=>b.revenue-a.revenue)}
export function csvString(rows){return rows.map(r=>r.map(v=>{const s=String(v??'');const safe=typeof v==='string'&&/^[=+\-@\t\r]/.test(s)?"'"+s:s;return '"'+safe.replace(/"/g,'""')+'"'}).join(',')).join('\r\n')}
