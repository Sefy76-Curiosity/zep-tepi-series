/* Shared Zep Tepi PDF translation reader. No accounts, keys, paid endpoints or ads. */
const $ = id => document.getElementById(id);
const PDF_ROOT = 'https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38';
const languages = {
  es: {name:'Spanish',native:'Español',model:'Xenova/opus-mt-en-es',revision:'4b002a4c7edd54a7ced58877258b87f7efd3f892',mb:114},
  fr: {name:'French',native:'Français',model:'Xenova/opus-mt-en-fr',revision:'28726206f80896b90035bd99cccd5cc1e151f916',mb:108},
  de: {name:'German',native:'Deutsch',model:'Xenova/opus-mt-en-de',revision:'1ca130c44c4c5441ef16d48aae521a424ab644f7',mb:107},
  it: {name:'Italian',native:'Italiano',model:'Xenova/opus-mt-en-it',revision:'075406e3c8c2c30634d4a1bd8f00c21d9e162011',mb:130},
  ar: {name:'Arabic',native:'العربية',model:'Xenova/opus-mt-en-ar',revision:'034a684356c19021a187cda4d7f823298b913921',mb:112,rtl:true},
  he: {name:'Hebrew',native:'עברית',model:'sivelsguy/opus-mt-en-he-onnx',revision:'fc3befc3af12cd004ae65e9c36ea77858c19157c',mb:148,rtl:true,preferLocal:true},
  'pt-BR': {name:'Brazilian Portuguese',native:'Português do Brasil',model:'Xenova/opus-mt-en-ROMANCE',revision:'9d2ba69ac80c8e8453c3d9a1e2323a0e7b8ca3cd',mb:114,preferLocal:true},
  pl: {name:'Polish',native:'Polski',model:'Xenova/opus-mt-en-mul',revision:'e57f9759f8e1e9ed97067bfc11e53e1eab63e57e',mb:113},
  hi: {name:'Hindi',native:'हिन्दी',model:'Xenova/opus-mt-en-hi',revision:'7aad72006a1588a9c3485ed6203aed99eebbc872',mb:110},
  'zh-Hans': {name:'Simplified Chinese',native:'简体中文',model:'Xenova/opus-mt-en-zh',revision:'046f55aec303cdee3e0318604406d4df20f1e8ea',mb:114,preferLocal:true},
  'zh-Hant': {name:'Traditional Chinese',native:'繁體中文',model:'Xenova/opus-mt-en-zh',revision:'046f55aec303cdee3e0318604406d4df20f1e8ea',mb:114,preferLocal:true}
};
let pdfjs, pdf, pageNumber=1, renderSerial=0, renderTask, textTask, translateSerial=0;
let translating=false, translationEnabled=false, worker, workerKey, workerReady, rpcSerial=0, nativeTranslator, nativeLanguage;
const pending=new Map(), pageCache=new Map(), translatedCache=new Map(), consented=new Set();
try {const saved=localStorage.getItem('zep-tepi-reader-language');if(Object.hasOwn(languages,saved))$('language').value=saved;}catch{}
let lastSearch='', lastMatchPage=0, resizeTimer, findSerial=0;
const status=(text,error=false)=>{ $('translation-status').textContent=text; $('translation-status').classList.toggle('error',error); };
const pdfStatus=(text,error=false)=>{ $('pdf-status').textContent=text; $('pdf-status').classList.toggle('error',error); };
let fileURL;
try {
  fileURL=new URL(new URLSearchParams(location.search).get('file')||'../Eye_Of_The_Sahara_Hypothesis.pdf',location.href);
  if(fileURL.origin!==location.origin||!fileURL.pathname.toLowerCase().endsWith('.pdf')||fileURL.username||fileURL.password) throw Error('Choose a PDF on this website.');
  $('original').href=fileURL.href;
  const title=new URLSearchParams(location.search).get('title');
  if(title)document.title=title.slice(0,180)+' · PDF & translation';
} catch(e) { pdfStatus(e.message,true); }
function clearWorker(reason='Translation cancelled.') {
  if(worker) worker.terminate();
  worker=null; workerKey=null; workerReady=null;
  for(const job of pending.values()) job.reject(new Error(reason));
  pending.clear();
}
function cancelTranslation(message,resetAuto=false) {
  translateSerial++;
  if(translating) { clearWorker(); if(nativeTranslator){try{nativeTranslator.destroy();}catch{}nativeTranslator=null;nativeLanguage=null;} }
  if(resetAuto) translationEnabled=false;
  translating=false; $('stop').hidden=true; $('translate-page').disabled=false; $('progress').hidden=true;
  if(message) status(message);
}
function updateProgress(value) {
  const p=$('progress'); p.hidden=false;
  if(Number.isFinite(value)) p.value=Math.max(0,Math.min(100,value)); else p.removeAttribute('value');
}
function chunks(text,limit=520) {
  const sentences=typeof Intl.Segmenter==='function'?[...new Intl.Segmenter('en',{granularity:'sentence'}).segment(text)].map(x=>x.segment):text.split(/(?<=[.!?])\s+/u);
  const out=[];let current='';
  for(let sentence of sentences) {
    sentence=sentence.trim(); if(!sentence) continue;
    if(sentence.length>limit) {
      if(current){out.push(current);current='';}
      let part='';
      for(const word of sentence.split(/\s+/u)) {if(part&&part.length+word.length+1>limit){out.push(part);part='';}part+=(part?' ':'')+word;}
      if(part)out.push(part);
    } else if(current&&current.length+sentence.length+1>limit){out.push(current);current=sentence;} else current+=(current?' ':'')+sentence;
  }
  if(current)out.push(current); return out;
}
function paragraphs(content) {
  const lines=[];let words=[],y=null,height=0,lastRight=null;
  function flush(){if(words.length){lines.push({text:words.join('').replace(/\s+/gu,' ').trim(),y,height:height||10});words=[];}lastRight=null;}
  for(const item of content.items) {
    if(typeof item.str!=='string')continue;
    const iy=item.transform?.[5]??y, ih=Math.abs(item.height||item.transform?.[3]||10);
    if(words.length&&y!==null&&Math.abs(iy-y)>Math.max(2,Math.min(height,ih)*.45))flush();
    if(!words.length){y=iy;height=ih;}
    if(item.str){
      const gap=lastRight===null?0:item.transform[4]-lastRight;
      const prefix=words.length&&!/\s$/u.test(words[words.length-1])&&!/^\s/u.test(item.str)&&gap>Math.max(.35,Math.min(height,ih)*.12)?' ':'';
      words.push(prefix+item.str);lastRight=item.transform[4]+item.width;
    }
    if(item.hasEOL)flush();
  }
  flush();let result=[],part='',previous=null;
  for(const line of lines){
    const gap=previous?Math.abs(previous.y-line.y):0;
    const boundary=previous&&(gap>Math.max(previous.height,line.height)*1.55||Math.abs(previous.height-line.height)>2||previous.text.length<45);
    if(boundary&&part){result.push(part);part='';}
    part+=(part?' ':'')+line.text;previous=line;
  }
  if(part)result.push(part);
  return result.filter(Boolean).flatMap(t=>chunks(t));
}
async function textForPage(n) {
  if(!pageCache.has(n))pageCache.set(n,pdf.getPage(n).then(p=>p.getTextContent()).then(content=>{const blocks=paragraphs(content);return {content,blocks,plain:blocks.join(' ')};}).catch(e=>{pageCache.delete(n);throw e;}));
  return pageCache.get(n);
}
async function renderPage(n) {
  if(!pdf||$('paper-area').clientWidth<20)return;
  const serial=++renderSerial; const old=renderTask; if(old)old.cancel(); if(textTask)textTask.cancel();
  try { if(old)await old.promise.catch(()=>{}); const p=await pdf.getPage(n);if(serial!==renderSerial)return;
    const base=p.getViewport({scale:1}); const fit=Math.max(.15,($('paper-area').clientWidth-32)/base.width);
    const scale=$('zoom').value==='fit'?fit:Number($('zoom').value);const view=p.getViewport({scale});
    const ratio=Math.min(devicePixelRatio||1,2),canvas=$('canvas'),paper=$('paper');
    paper.style.width=view.width+'px';paper.style.height=view.height+'px';paper.style.setProperty('--scale-factor',scale);paper.style.setProperty('--user-unit','1');
    canvas.width=Math.floor(view.width*ratio);canvas.height=Math.floor(view.height*ratio);canvas.style.width=view.width+'px';canvas.style.height=view.height+'px';
    renderTask=p.render({canvasContext:canvas.getContext('2d',{alpha:false}),viewport:view,transform:ratio===1?null:[ratio,0,0,ratio,0,0]});await renderTask.promise;
    if(serial!==renderSerial)return;const {content}=await textForPage(n);if(serial!==renderSerial)return;
    $('text-layer').replaceChildren();textTask=new pdfjs.TextLayer({textContentSource:content,container:$('text-layer'),viewport:view});await textTask.render();
    if(serial!==renderSerial)return;
    $('page').value=n;$('prev').disabled=n<=1;$('next').disabled=n>=pdf.numPages;
    $('canvas').setAttribute('aria-label',`Original PDF, page ${n} of ${pdf.numPages}`);
    pdfStatus(`Page ${n} of ${pdf.numPages} · Original PDF unchanged · Select text to copy`);
  }catch(e){if(e.name!=='RenderingCancelledException'&&serial===renderSerial)pdfStatus('Could not render this page. Use Original PDF above. '+e.message,true);}
}
async function goPage(n) {
  if(!pdf)return; n=Math.min(pdf.numPages,Math.max(1,Math.trunc(Number(n)||1)));
  const changed=n!==pageNumber;pageNumber=n;
  $('page').value=n;$('prev').disabled=n<=1;$('next').disabled=n>=pdf.numPages;
  pdfStatus(`Page ${n} of ${pdf.numPages} · Original PDF unchanged`);
  if(changed){cancelTranslation();$('paper-area').scrollTop=0;$('translation-body').replaceChildren();status(`Page ${n}. Select Translate page to translate it.`);}
  await renderPage(n);
  if(changed&&translationEnabled&&$('auto').checked&&!$('translation-panel').hidden)translatePage();
}
function rpc(type,data={}) {
  return new Promise((resolve,reject)=>{if(!worker){reject(Error('Translation worker stopped.'));return;}const id=++rpcSerial;pending.set(id,{resolve,reject});worker.postMessage({id,type,...data});});
}
async function localEngine(lang,serial) {
  const config=languages[lang];
  if(!config?.model)throw Error('No downloadable translation model is configured for this language.');
  if(!consented.has(lang)) {
    const allowed=await downloadConsent(lang);if(serial!==translateSerial)throw Error('Cancelled.');
    if(!allowed)throw Error('Download declined. Your original PDF remains available.');consented.add(lang);
  }
  if(serial!==translateSerial)throw Error('Cancelled.');
  if(workerKey!==lang||!worker) {
    clearWorker();workerKey=lang;worker=new Worker(new URL('translate-worker.js?v=standard-20261127-1',import.meta.url),{type:'module'});
    worker.onmessage=e=>{const d=e.data;if(d.type==='progress'){if(serial===translateSerial||workerKey===lang){status(d.message||'Loading local translation engine…');updateProgress(d.progress);}return;}const task=pending.get(d.id);if(!task)return;pending.delete(d.id);d.error?task.reject(Error(d.error)):task.resolve(d);};
    worker.onerror=e=>{e.preventDefault();clearWorker('The local translation engine could not load. Check connectivity, available memory and browser support.');};
    workerReady=rpc('init',{model:config.model,revision:config.revision,traditional:lang==='zh-Hant'});
  }
  status('Loading the local translation model. Cached files will be reused if available…');updateProgress();await workerReady;
  if(serial!==translateSerial)throw Error('Cancelled.');
  $('engine-label').textContent=`On-device OPUS-MT · English → ${config.name} · downloadable model`;
  return text=>rpc('translate',{text}).then(d=>d.text);
}
function withTimeout(promise,ms){return new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(Error('Browser translator did not respond in time.')),ms);Promise.resolve(promise).then(v=>{clearTimeout(timer);resolve(v);},e=>{clearTimeout(timer);reject(e);});});}
async function engine(lang,serial) {
  if($('engine-choice').value!=='local'&&!languages[lang].preferLocal&&'Translator' in self) {
    try {
      const options={sourceLanguage:'en',targetLanguage:lang};
      const available=await withTimeout(self.Translator.availability(options),5000);
      if(serial!==translateSerial)throw Error('Cancelled.');
      if(available!=='unavailable') {
        if(nativeLanguage!==lang||!nativeTranslator) {
          if(nativeTranslator)nativeTranslator.destroy();
          status('Preparing your browser’s on-device translator. A language-pack download may be needed…');updateProgress();
          const request=self.Translator.create({...options,monitor(m){m.addEventListener('downloadprogress',e=>{if(serial===translateSerial)updateProgress(e.loaded*100);});}});
          let created;try{created=await withTimeout(request,60000);}catch(e){request.then(t=>t.destroy()).catch(()=>{});throw e;}
          if(serial!==translateSerial){created.destroy();throw Error('Cancelled.');}
          nativeTranslator=created;nativeLanguage=lang;
        }
        $('engine-label').textContent=`Browser-provided on-device translation · English → ${languages[lang].name}`;
        return text=>nativeTranslator.translate(text);
      }
    } catch(e) {if(serial!==translateSerial)throw e;nativeTranslator=null;nativeLanguage=null;}
  }
  return localEngine(lang,serial);
}
function downloadConsent(lang) {
  const d=$('download-dialog'),config=languages[lang];
  const reason=config.preferLocal?`${config.name} uses the downloadable on-device engine in this reader.`:$('engine-choice').value==='local'?'You selected the downloadable on-device engine.':'Your browser’s built-in translator is unavailable for this language.';
  $('download-description').textContent=`${reason} The ${config.name} model needs about ${config.mb} MB for model weights, plus the reader runtime and tokenizer. No model download has started. Select “Download & translate” below to begin; previously cached files will be reused where available.`;
  return new Promise(resolve=>{
    const finish=value=>{d.close();$('download-yes').onclick=null;$('download-no').onclick=null;d.oncancel=null;resolve(value);};
    $('download-yes').onclick=()=>finish(true);$('download-no').onclick=()=>finish(false);d.oncancel=e=>{e.preventDefault();finish(false);};
    d.showModal();$('download-no').focus();
  });
}
function appendSegment(source,text,lang) {
  const section=document.createElement('section');section.className='segment';
  const t=document.createElement('p');t.className='translated-text';t.lang=lang;t.dir=languages[lang].rtl?'rtl':'auto';t.textContent=text;
  const s=document.createElement('p');s.className='english-text';s.lang='en';s.textContent=source;
  section.append(t,s);$('translation-body').append(section);
}
async function translatePage() {
  if(!pdf){status('Wait for the PDF to finish opening.',true);return;}
  cancelTranslation();const serial=++translateSerial,n=pageNumber,lang=$('language').value,cacheKey=n+':'+lang;
  const body=$('translation-body');body.replaceChildren();
  const cached=translatedCache.get(cacheKey);
  if(cached){for(const [a,b] of cached)appendSegment(a,b,lang);status(`Page ${n} · ${languages[lang].name} · saved in this reading session`);translationEnabled=true;return;}
  translating=true;$('translate-page').disabled=true;$('stop').hidden=false;status('Preparing on-device translation…');
  try {
    // Prepare the native engine during the initiating user gesture, before PDF extraction.
    const preparedEngine=engine(lang,serial);const textResult=await textForPage(n);const translate=await preparedEngine;
    if(serial!==translateSerial)return;
    const blocks=textResult.blocks.filter(x=>x.trim());if(!blocks.length)throw Error('No selectable text was found on this page. This pilot does not include OCR; consult the original PDF.');
    const done=[];translationEnabled=true;
    for(let i=0;i<blocks.length;i++) {
      if(serial!==translateSerial)return;
      status(`Translating page ${n} into ${languages[lang].name} · passage ${i+1} of ${blocks.length}…`);updateProgress(i/blocks.length*100);
      const source=blocks[i];
      // Small OPUS models handle all-caps prose headings poorly. Normalize casing for inference only;
      // keep the extracted English and original PDF unchanged. Do not normalize short acronyms.
      const input=source.length<180&&source.split(/\s+/u).length>=5&&source===source.toUpperCase()?source[0]+source.slice(1).toLowerCase():source;
      const output=/^[\s\d.,:;()\[\]–—−+/*=°′″%]+$/u.test(source)?source:await translate(input);
      if(serial!==translateSerial)return;
      if(!output?.trim())throw Error('The translation engine returned no text.');
      done.push([source,output]);appendSegment(source,output,lang);
    }
    translatedCache.set(cacheKey,done);status(`Page ${n} · ${languages[lang].name} · complete · unreviewed machine translation`);
  } catch(e) {if(serial===translateSerial){status(e.message||'Translation could not finish. The original remains available.',true);clearWorker();}}
  finally {if(serial===translateSerial){translating=false;$('stop').hidden=true;$('translate-page').disabled=false;$('progress').hidden=true;}}
}
function toggleTranslation() {
  const open=$('translation-panel').hidden;
  if(!open)cancelTranslation('Translation paused.');
  $('translation-panel').hidden=!open;$('workspace').classList.toggle('translating',open);document.body.classList.toggle('translation-open',open);if(open)mobileView('translation');$('translate-toggle').setAttribute('aria-expanded',String(open));$('translate-toggle').textContent=open?'Hide translation':'Translate';
  setTimeout(()=>renderPage(pageNumber),30);
}
async function findNext(e) {
  e?.preventDefault();if(!pdf)return;const q=$('search').value.trim().toLocaleLowerCase();if(!q)return;
  const serial=++findSerial,start=q===lastSearch?lastMatchPage%pdf.numPages:pageNumber-1;lastSearch=q;$('search-result').textContent='Searching…';
  try{for(let i=0;i<pdf.numPages;i++){const n=(start+i)%pdf.numPages+1;const p=await textForPage(n);if(serial!==findSerial)return;if(p.plain.toLocaleLowerCase().includes(q)){lastMatchPage=n;await goPage(n);$('search-result').textContent=`Found on page ${n}`;return;}}$('search-result').textContent='No matches';}catch(e){$('search-result').textContent='Search could not finish';}
}
$('prev').onclick=()=>goPage(pageNumber-1);$('next').onclick=()=>goPage(pageNumber+1);$('page').onchange=()=>goPage($('page').value);$('zoom').onchange=()=>renderPage(pageNumber);
$('translate-toggle').onclick=toggleTranslation;$('translate-page').onclick=()=>translatePage();
$('stop').onclick=()=>cancelTranslation('Stopped. Completed passages remain visible. Select Translate page to start again.',true);
$('language').onchange=()=>{try{localStorage.setItem('zep-tepi-reader-language',$('language').value);}catch{}cancelTranslation('Language changed. Select Translate page to begin.',true);$('translation-body').replaceChildren();};
$('show-source').onchange=()=> $('translation-body').classList.toggle('show-source',$('show-source').checked);
$('engine-choice').onchange=()=>cancelTranslation('Engine changed. Select Translate page to begin.',true);
function mobileView(view){document.body.dataset.mobileView=view;$('mobile-original').setAttribute('aria-pressed',String(view==='original'));$('mobile-translation').setAttribute('aria-pressed',String(view==='translation'));if(view==='original')setTimeout(()=>renderPage(pageNumber),30);}
$('mobile-original').onclick=()=>mobileView('original');$('mobile-translation').onclick=()=>mobileView('translation');
function closeFind(){$('find-bar').hidden=true;$('find-toggle').setAttribute('aria-expanded','false');findSerial++;$('find-toggle').focus();}
$('find-toggle').onclick=()=>{if(!$('find-bar').hidden){closeFind();return;}$('find-bar').hidden=false;$('find-toggle').setAttribute('aria-expanded','true');$('search').focus();};$('find-close').onclick=closeFind;$('find-bar').onsubmit=findNext;
new ResizeObserver(()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(()=>{if(pdf&&$('zoom').value==='fit')renderPage(pageNumber);},160);}).observe($('paper-area'));
document.addEventListener('keydown',e=>{
  if(e.key==='Escape'){if($('download-dialog').open)return;if(!$('find-bar').hidden){e.preventDefault();closeFind();return;}try{if(parent!==self)parent.postMessage({type:'zep-reader-close'},location.origin);}catch{}return;}
  if(/input|textarea|select/i.test(e.target.tagName)||e.ctrlKey||e.metaKey||e.altKey)return;
  if(e.key==='ArrowRight'||e.key==='PageDown'){e.preventDefault();goPage(pageNumber+1);}if(e.key==='ArrowLeft'||e.key==='PageUp'){e.preventDefault();goPage(pageNumber-1);}
});
addEventListener('pagehide',()=>{cancelTranslation();clearWorker();nativeTranslator?.destroy();pdf?.destroy();});
// The homepage mode switch enters directly into the translation layout, without
// starting inference or downloading a model until the reader approves it.
if(new URLSearchParams(location.search).get('panel')==='1'){
  toggleTranslation();$('translate-toggle').hidden=true;
}
(async()=>{try {
  if(!fileURL)return;
  pdfjs=await import(PDF_ROOT+'/build/pdf.min.mjs');pdfjs.GlobalWorkerOptions.workerSrc=PDF_ROOT+'/build/pdf.worker.min.mjs';
  pdf=await pdfjs.getDocument({url:fileURL.href,isEvalSupported:false,useSystemFonts:true,standardFontDataUrl:PDF_ROOT+'/standard_fonts/',cMapUrl:PDF_ROOT+'/cmaps/',cMapPacked:true}).promise;
  $('page-count').textContent='/ '+pdf.numPages;$('page').max=pdf.numPages;$('page').disabled=false;$('next').disabled=pdf.numPages<=1;pdfStatus(`Page 1 of ${pdf.numPages} · Original PDF unchanged`);await renderPage(1);
}catch(e){pdfStatus('Could not open the PDF reader. Use Original PDF above. '+e.message,true);}})();
