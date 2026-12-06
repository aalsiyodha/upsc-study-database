'use strict';
const $=id=>document.getElementById(id), norm=s=>String(s).replace(/\\r\\n|\\n|\\r/g,'\n').replace(/\s+/g,' ').trim(), parse=s=>s.trim().startsWith('[')?JSON.parse(s):s.split(/\r?\n/).filter(x=>x.trim()).map(JSON.parse);
let qs=[],queue=[],corrections={},list=[],idx=0,grid=[['',''],['','']],demo=false;
const key='upsc-layout-review-v1';
try{corrections=JSON.parse(localStorage.getItem(key)||'{}')}catch{}
const status=s=>$('status').textContent=s;
function persist(){if(!demo){try{localStorage.setItem(key,JSON.stringify(corrections))}catch{status('Local storage unavailable: export before closing.')}}}
async function read(id){const f=$(id).files[0];return f?parse(await f.text()):[]}
async function load(){try{qs=await read('questions');queue=await read('queue');demo=false;idx=0;if(qs.length&&queue.length){refresh();status('Loaded '+queue.length+' review records.')}}catch(e){status('Load error: '+e.message)}}
$('questions').onchange=load;$('queue').onchange=load;
function refresh(){const map=new Map(qs.map(q=>[q.id,q]));list=queue.filter(q=>map.has(q.question_id)&&['prelims-gs1','prelims-csat'].includes(q.paper)).map(q=>({...q,q:map.get(q.question_id)})).filter(x=>(!$('paper').value||x.paper===$('paper').value)&&(!$('state').value||($('state').value==='reviewed')===!!corrections[x.question_id]));idx=Math.max(0,Math.min(idx,list.length-1));render()}
function element(tag,text){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e}
function renderTable(){const t=element('table');grid.forEach((row,i)=>{const tr=element('tr');row.forEach((v,j)=>{const td=element(i?'td':'th'),input=element('input');input.value=v;input.setAttribute('aria-label','Row '+(i+1)+' column '+(j+1));input.oninput=()=>{grid[i][j]=input.value;preview()};td.append(input);tr.append(td)});t.append(tr)});$('editor').replaceChildren(t);preview()}
function preview(){const t=element('table');grid.forEach((row,i)=>{const tr=element('tr');row.forEach(v=>tr.append(element(i?'td':'th',v)));t.append(tr)});$('preview').replaceChildren(element('pre',$('before').value),t,element('pre',$('after').value))}
function render(){$('main').hidden=!list.length;if(!list.length){status('No matching records. Change filters or load files.');return}const x=list[idx],q=x.q,c=corrections[q.id];$('counter').textContent=(idx+1)+' / '+list.length;$('meta').textContent=q.paper+' · '+q.year+' · '+q.id+(c?' · reviewed':'');$('raw').textContent=q.text.replace(/\\n/g,'\n');$('options').textContent=(q.options||[]).map((o,i)=>String.fromCharCode(65+i)+'. '+o).join('\n');const url=q.source?.url||'';$('source').href=/^https?:\/\//.test(url)?url:'https://upsc.gov.in/examinations/previous-question-papers';$('before').value='';$('after').value='';$('evidence').value=c?.evidence_note||'';grid=[['',''],['','']];if(c?.content_blocks){const n=c.content_blocks.findIndex(b=>b.type==='table');if(n>=0){const t=c.content_blocks[n];grid=[t.headers,...t.rows].map(r=>[...r]);$('before').value=c.content_blocks.slice(0,n).map(b=>b.text||'').join('\n');$('after').value=c.content_blocks.slice(n+1).map(b=>b.text||'').join('\n')}}$('reason').textContent='Flagged because the extracted text may contain a table or matching pairs. This is not necessarily an error.';suggest(q,c);renderTable();$('prev').disabled=idx===0;$('next').disabled=idx===list.length-1}
$('paper').onchange=$('state').onchange=()=>{idx=0;refresh()};$('prev').onclick=()=>{idx--;render()};$('next').onclick=$('skip').onclick=()=>{if(idx<list.length-1){idx++;render()}};
$('before').oninput=$('after').oninput=preview;
$('addrow').onclick=()=>{grid.push(grid[0].map(()=>''));renderTable()};$('remrow').onclick=()=>{if(grid.length>2)grid.pop();renderTable()};$('addcol').onclick=()=>{grid.forEach(r=>r.push(''));renderTable()};$('remcol').onclick=()=>{if(grid[0].length>2)grid.forEach(r=>r.pop());renderTable()};
function save(kind){const q=list[idx].q,note=$('evidence').value.trim()||'Manual review of displayed source transcription; official paper not independently checked.';let blocks=[];if(kind==='table'){if(grid.some(r=>r.some(c=>!c.trim()))){status('Fill every cell before saving.');return}if($('before').value.trim())blocks.push({type:'text',text:$('before').value});blocks.push({type:'table',headers:grid[0],rows:grid.slice(1)});if($('after').value.trim())blocks.push({type:'text',text:$('after').value});const linear=blocks.map(b=>b.type==='text'?b.text:[...b.headers,...b.rows.flat()].join(' ')).join(' ');if(norm(linear)!==norm(q.text)){status('Text mismatch. Preserve original wording, labels and order. Do not guess missing content.');return}}if(demo){status('Sample validated. Demo corrections are not exported.');return}corrections[q.id]={question_id:q.id,source_text:q.text,text_sha256:list[idx].text_sha256,decision:kind,content_blocks:blocks,evidence_note:note};persist();status('Saved locally: '+Object.keys(corrections).length+' corrections.');if($('state').value){refresh();}else if(idx<list.length-1){idx++;render()}else render()}
$('approve').onclick=()=>save('table');$('plain').onclick=()=>save('no_table');
$('export').onclick=()=>{const a=element('a');const u=URL.createObjectURL(new Blob([JSON.stringify({schema_version:1,corrections:Object.values(corrections)},null,2)],{type:'application/json'}));a.href=u;a.download='layout-corrections.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)};
$('resume').onchange=async()=>{try{const x=JSON.parse(await $('resume').files[0].text());if(x.schema_version!==1||!Array.isArray(x.corrections))throw Error('Unexpected format');for(const c of x.corrections){if(typeof c.question_id!=='string'||typeof c.source_text!=='string'||!['table','no_table'].includes(c.decision))throw Error('Invalid correction');}for(const c of x.corrections)corrections[c.question_id]=c;persist();refresh();status('Resumed '+x.corrections.length+' corrections.')}catch(e){status(e.message)}};
$('demo').onclick=()=>{demo=true;qs=[{id:'demo',paper:'prelims-gs1',year:2024,text:'Match the following\nCountry Capital\nIndia New Delhi\nJapan Tokyo\nChoose the correct answer.',options:['A','B','C','D'],source:{}}];queue=[{question_id:'demo',paper:'prelims-gs1'}];$('paper').value=$('state').value='';idx=0;refresh();$('before').value='Match the following';$('after').value='Choose the correct answer.';grid=[['Country','Capital'],['India','New Delhi'],['Japan','Tokyo']];renderTable();status('Demo only; no real question data or changes.');};

function suggest(q,c){
 const raw=q.text.replace(/\\r\\n|\\n|\\r/g,'\n'), lines=raw.split(/\n/), candidates=[];
 // Candidate splits only at retained whitespace or explicit delimiters; never invent wording.
 for(const sep of [/\t+/,/ {2,}/,/\s*\|\s*/]){
  for(let i=0;i<lines.length;i++){
   const first=lines[i].trim().split(sep).map(x=>x.trim());
   if(first.length<2||first.length>5||first.some(x=>!x))continue;
   const rows=[first];let j=i+1;
   while(j<lines.length){const row=lines[j].trim().split(sep).map(x=>x.trim());if(row.length!==first.length||row.some(x=>!x))break;rows.push(row);j++}
   if(rows.length<2)continue;
   const before=lines.slice(0,i).join('\n'),after=lines.slice(j).join('\n');
   if(norm([before,...rows.flat(),after].join(' '))!==norm(raw))continue;
   if(!candidates.some(x=>JSON.stringify(x.rows)===JSON.stringify(rows)))candidates.push({before,after,rows});
   i=j-1;
  }
 }
 const choices=$('choices');choices.replaceChildren();
 function use(x){grid=x.rows.map(r=>[...r]);$('before').value=x.before;$('after').value=x.after;$('edit').open=false;renderTable()}
 candidates.forEach((x,i)=>{const b=element('button','Layout '+(i+1)+' · '+x.rows[0].length+' columns');b.onclick=()=>use(x);choices.append(b)});
 $('suggestion').textContent=candidates.length?'Suggested from original spacing. Check the preview before approving.':'No reliable automatic split. Use the editor only if you can identify the table; otherwise skip or mark no table needed.';
 $('edit').open=!candidates.length;
 if(!c&&candidates.length)use(candidates[0]);
}
async function autoLoad(){
 try{
  const res=await fetch('review-queue.json',{cache:'no-cache'});if(!res.ok)throw Error('Queue unavailable');
  const x=await res.json();if(!Array.isArray(x.questions)||!Array.isArray(x.queue)||!x.queue.length)throw Error('Invalid queue');
  qs=x.questions;queue=x.queue;demo=false;idx=0;refresh();
  status('Prelims review: '+queue.filter(x=>corrections[x.question_id]).length+' of '+queue.length+' saved. Changes are local until exported.');
 }catch(e){status('Automatic queue could not load. Refresh the page or use the optional file import. '+e.message)}
}
autoLoad();
