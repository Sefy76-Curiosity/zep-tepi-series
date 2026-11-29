/* Inference runs in a dedicated worker so navigation and Stop remain responsive. */
const allowed = new Map([
 ['Xenova/opus-mt-en-es','4b002a4c7edd54a7ced58877258b87f7efd3f892'],
 ['Xenova/opus-mt-en-fr','28726206f80896b90035bd99cccd5cc1e151f916'],
 ['Xenova/opus-mt-en-de','1ca130c44c4c5441ef16d48aae521a424ab644f7'],
 ['Xenova/opus-mt-en-it','075406e3c8c2c30634d4a1bd8f00c21d9e162011'],
 ['Xenova/opus-mt-en-ar','034a684356c19021a187cda4d7f823298b913921'],
 ['sivelsguy/opus-mt-en-he-onnx','fc3befc3af12cd004ae65e9c36ea77858c19157c'],
 ['Xenova/opus-mt-en-ROMANCE','9d2ba69ac80c8e8453c3d9a1e2323a0e7b8ca3cd'],
 ['Xenova/opus-mt-en-mul','e57f9759f8e1e9ed97067bfc11e53e1eab63e57e'],
 ['Xenova/opus-mt-en-hi','7aad72006a1588a9c3485ed6203aed99eebbc872'],
 ['Xenova/opus-mt-en-zh','046f55aec303cdee3e0318604406d4df20f1e8ea']
]);
let translator, hebrew=false, brazilianPortuguese=false, polish=false, chineseConverter=null;
function hebrewPieces(text) {
 const sentences=typeof Intl.Segmenter==='function'?[...new Intl.Segmenter('en',{granularity:'sentence'}).segment(text)].map(s=>s.segment):[text];
 const parts=[];
 for(const sentence of sentences) {
  // Semicolon-separated keyword lists and long multi-clause prose otherwise provoke repetition.
  for(const clause of sentence.split(/(?<=;)\s+/u)) {
   let current='';
   for(const word of clause.trim().split(/\s+/u)) {
    if(current&&current.length+word.length+1>200){parts.push(current);current='';}
    current+=(current?' ':'')+word;
   }
   if(current)parts.push(current);
  }
 }
 return parts;
}
async function translateHebrew(text) {
 // Preserve bibliographic identifiers instead of allowing the model to rewrite them.
 if(/(?:\bDOI\s*:|\bCC BY(?:-|\s)|©)/u.test(text))return text;
 if(text.trim().toLowerCase()==='abstract')return 'תקציר';
 const output=[];
 const normalized=text.normalize('NFKC').replace(/[“”]/gu,'"').replace(/[‘’]/gu,"'").replace(/[–—]/gu,'-');
 for(const piece of hebrewPieces(normalized)) {
  const maxTokens=Math.min(192,Math.max(40,Math.ceil(piece.split(/\s+/u).length*3.5)+12));
  const result=await translator(piece,{max_new_tokens:maxTokens,num_beams:3,do_sample:false,repetition_penalty:1.12,no_repeat_ngram_size:3,early_stopping:true});
  const translated=result?.[0]?.translation_text;
  if(typeof translated!=='string'||!translated.trim())throw Error('The Hebrew model returned no translation.');
  output.push(translated.trim());
 }
 return output.join(' ');
}
self.onmessage = async ({data}) => {
 const {id,type}=data;
 try {
  if(type==='init') {
   if(allowed.get(data.model)!==data.revision)throw Error('Unknown translation model or revision.');
   self.postMessage({type:'progress',message:'Loading the free on-device translation runtime…'});
   const {pipeline,env}=await import('https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.8.1/dist/transformers.min.js');
   env.allowLocalModels=false;env.useBrowserCache=true;
   env.backends.onnx.wasm.numThreads=1;env.backends.onnx.wasm.proxy=false;
   let lastProgress=0;
   hebrew=data.model==='sivelsguy/opus-mt-en-he-onnx';
   brazilianPortuguese=data.model==='Xenova/opus-mt-en-ROMANCE';
   polish=data.model==='Xenova/opus-mt-en-mul';
   chineseConverter=null;
   if(data.model==='Xenova/opus-mt-en-zh') {
    const {Converter}=await import('https://cdn.jsdelivr.net/npm/opencc-js@1.0.5/dist/esm/full.js');
    chineseConverter=Converter({from:'cn',to:data.traditional===true?'hk':'cn'});
   }
   translator=await pipeline('translation',data.model,{
    revision:data.revision,device:'wasm',dtype:'q8',
    progress_callback(p){
     const now=performance.now();if(now-lastProgress<180&&p.status!=='done')return;lastProgress=now;
     const file=p.file||'model files';let message='Preparing '+file+'…';
     if(p.status==='progress'&&Number.isFinite(p.loaded)&&Number.isFinite(p.total))message=`Downloading ${file}: ${(p.loaded/1e6).toFixed(1)} / ${(p.total/1e6).toFixed(1)} MB`;
     if(p.status==='done')message='Loaded '+file;
     self.postMessage({type:'progress',message,progress:p.progress});
    }
   });self.postMessage({id,type:'ready'});
  } else if(type==='translate') {
   if(!translator)throw Error('Translation model is not ready.');
   if(typeof data.text!=='string'||data.text.length>4000)throw Error('Invalid text passage.');
   // This model's frequent, trained Brazilian target token is distinct from >>pt_PT<<.
   const input=brazilianPortuguese?'>>pt_br<< '+data.text:polish?'>>pol<< '+data.text:data.text;
   const result=hebrew?null:await translator(input,{max_new_tokens:384,num_beams:3,do_sample:false});
   let text=hebrew?await translateHebrew(data.text):result?.[0]?.translation_text;
   if(chineseConverter&&typeof text==='string')text=chineseConverter(text);
   if(typeof text!=='string'||!text.trim())throw Error('The model returned no translation.');
   self.postMessage({id,type:'translated',text});
  } else throw Error('Unknown worker request.');
 }catch(e){self.postMessage({id,error:e.message||String(e)});}
};
