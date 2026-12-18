/* UI fixed to Simplified Chinese. Interpolated content is opaque. */
(function(root){
 'use strict';
 const messages=/*__LOCALES__*/{};
 const supported=['zh-CN'],storageKey='stagebook.ui-language';
 function normalize(){return 'zh-CN';}
 let language='zh-CN';
 try{root.localStorage?.setItem(storageKey,'zh-CN');}catch{}
 if(root.document?.documentElement){root.document.documentElement.setAttribute('lang','zh-CN');root.document.documentElement.setAttribute('data-ui-language','zh-CN');root.document.documentElement.setAttribute('dir','ltr');}
 const missing=new Set();
 function translated(source){return source;}
 function translateHTML(source){
  if(!/<[a-zA-Z/][^>]*>/.test(source))return translated(source);
  return source.split(/(<[^>]*>)/g).map(part=>part.startsWith('<')?part.replace(/\b(title|aria-label|placeholder|alt)="([^"]*)"/g,(_,name,text)=>name+'="'+translated(text)+'"'):translated(part)).join('');
 }
 function interpolate(source,values){return source.replace(/\{(\d+)\}/g,(all,index)=>Number(index)<values.length?String(values[index]??''):all);}
 function translate(source){return translateHTML(String(source));}
 function html(strings,...values){let source='';strings.forEach((part,index)=>{source+=part;if(index<values.length)source+='{'+index+'}';});return interpolate(translateHTML(source),values);}
 function setLanguage(value){if(value!=='zh-CN')return false;language='zh-CN';missing.clear();try{root.localStorage?.setItem(storageKey,'zh-CN');}catch{}if(root.document?.documentElement){root.document.documentElement.setAttribute('lang','zh-CN');root.document.documentElement.setAttribute('data-ui-language','zh-CN');root.document.documentElement.setAttribute('dir','ltr');}return true;}
 function applyStatic(doc=root.document){
  if(!doc?.querySelectorAll)return;
  doc.documentElement?.setAttribute('lang','zh-CN');
  for(const node of doc.querySelectorAll('[data-i18n]'))node.textContent=translated(node.getAttribute('data-i18n'));
  for(const name of ['title','aria-label','placeholder'])for(const node of doc.querySelectorAll('[data-i18n-'+name+']'))node.setAttribute(name,translated(node.getAttribute('data-i18n-'+name)));
 }
 function retranslateStatus(text){return text;}
 function exportHTML(source){return source.replace(/<html\b([^>]*)>/i,(_,attrs)=>'<html'+attrs.replace(/\s(?:lang|data-ui-language|dir)="[^"]*"/g,'')+' lang="zh-CN" data-ui-language="zh-CN" dir="ltr">');}
 const api={translate,html,applyStatic,setLanguage,retranslateStatus,exportHTML,normalize,supported,get language(){return language;},get missing(){return [...missing];},messages};
 root.StageI18n=api;if(typeof module!=='undefined'&&module.exports)module.exports=api;
})(typeof globalThis!=='undefined'?globalThis:this);
