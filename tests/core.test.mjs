import test from 'node:test';
import assert from 'node:assert/strict';
import {parseCSV,ingest,demo,aggregate,rfm,kmeans,summarize,segmentStats,csvString,SEGMENTS} from '../dist/core.mjs';
test('CSV parser supports quoted commas and escaped quotes',()=>{
 assert.deepEqual(parseCSV('a,b\r\n"hello, world","a""b"'),[['a','b'],['hello, world','a"b']]);
 assert.throws(()=>parseCSV('a,b\n"unterminated'));
});
test('ingestion reports invalid dates, missing IDs, and nonpositive transactions',()=>{
 const csv='customer_id,order_id,date,amount\nA,O1,2026-01-01,100\nA,O2,2026-02-30,100\nB,O3,2026-01-02,-20\n,O4,2026-01-02,20';
 const d=ingest(csv);assert.deepEqual(d.quality,{raw:4,valid:1,invalid:2,nonpositive:1});
});
test('distinct customer order aggregation reconciles line revenue',()=>{
 const d=ingest('customer_id,order_id,date,amount\nA,O1,2026-01-01,100\nA,O1,2026-01-01,50\nB,O1,2026-01-02,20');
 const c=aggregate(d.rows,'2026-01-02');assert.equal(c.length,2);assert.equal(c[0].frequency,1);assert.equal(c[0].monetary,150);assert.equal(c[0].recency,2);assert.equal(summarize(c).revenue,170);
});
test('RFM ties are stable and segment aggregates reconcile',()=>{
 const b=aggregate(demo().rows,'2026-12-31'); const r=rfm(b);
 assert.equal(r.length,1200);
 assert.deepEqual(rfm(b),r);
 const stats=segmentStats(r,SEGMENTS);
 assert.equal(stats.reduce((a,x)=>a+x.customers,0),1200);
 assert.ok(Math.abs(stats.reduce((a,x)=>a+x.revenue,0)-summarize(r).revenue)<0.001);
 assert.ok(r.every(c=>/^[1-5]{3}$/.test(c.score)));
});
test('k-means produces complete assignments and bounded diagnostic',()=>{
 const b=aggregate(demo().rows,'2026-12-31');
 const r=kmeans(b,4);assert.equal(r.customers.length,1200);
 assert.equal(new Set(r.customers.map(c=>c.segment)).size,4);
 assert.ok(r.silhouette>=-1&&r.silhouette<=1);assert.ok(r.iterations<=60);
});
test('empty aggregate and export formula escaping',()=>{
 assert.deepEqual(rfm([]),[]);assert.equal(summarize([]).customers,0);
 assert.equal(csvString([['=1+1','a,b',5]]),'"\'=1+1","a,b","5"');
});
