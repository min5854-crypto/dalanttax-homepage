window.__RUN = async (n, url, go)=>{
 if(!window.__P || window.__Purl!=url){window.__P=await fetch(url).then(r=>r.json()); window.__Purl=url;}
 const p = __P.find(x=>x.n==n); const sl=ms=>new Promise(s=>setTimeout(s,ms));
 const setv=(el,v)=>{const pr=el.tagName=='TEXTAREA'?HTMLTextAreaElement.prototype:HTMLInputElement.prototype;Object.getOwnPropertyDescriptor(pr,'value').set.call(el,v);el.focus();el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}));el.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',keyCode:13,bubbles:true}));el.blur();};
 const q=l=>{const a=[...document.querySelectorAll('input,textarea')].filter(e=>e.getAttribute('aria-label')==l);return a.find(e=>e.offsetParent)||a[a.length-1];};
 const hd=t=>[...document.querySelectorAll('[aria-expanded]')].find(e=>e.offsetParent&&e.textContent.trim().startsWith(t)&&e.textContent.trim().length<40);
 const exp=async t=>{const h=hd(t); if(h&&h.getAttribute('aria-expanded')=='false'){h.click(); await sl(600);}};
 for(let i=0;i<30&&!(q('제목')&&document.querySelector('.CodeMirror'));i++) await sl(500);
 setv(q('제목'),p.title);
 const cms=document.querySelectorAll('.CodeMirror'); const cm=cms[cms.length-1].CodeMirror; cm.setValue(p.html);
 await exp('게시 날짜');
 const r=[...document.querySelectorAll('[role=radio]')].find(e=>(e.getAttribute('aria-label')||'').includes('날짜 및 시간 설정')); if(r && r.getAttribute('aria-checked')!='true'){ r.click(); await sl(800);}
 const [y,m,d]=p.date.split('-').map(Number);
 setv(q('날짜'),`${y}년 ${m}월 ${d}일`); await sl(300); setv(q('시간'),'오전 9:00'); await sl(300);
 const dh=hd('게시 날짜').textContent.trim();
 await exp('라벨');
 const lt=q('쉼표로 라벨을 구분하세요.');
 if(!lt.value.includes(p.label)){ lt.focus(); setv(lt,p.label+','); lt.focus(); lt.dispatchEvent(new KeyboardEvent('keydown',{key:',',bubbles:true})); lt.blur(); await sl(500);}
 const out={n, title:q('제목').value.slice(0,20), dh, ltv:lt.value, ok:cm.getValue().length==p.html.length};
 const want=`${y}. ${m}. ${d}. 오전 9:00`;
 if(!dh.includes(`${String(y).slice(2)}. ${m}. ${d}. 오전 9:00`) || !out.ok){out.err='prefill'; return out;}
 if(!go) return out;
 await sl(800);
 const pub=[...document.querySelectorAll('[aria-label]')].find(e=>e.offsetParent&&/^(게시|업데이트)$/.test(e.getAttribute('aria-label').trim()));
 pub.click(); await sl(1500);
 const dlg=()=>[...document.querySelectorAll('[role=dialog],[role=alertdialog]')].find(e=>e.offsetParent);
 let dg=dlg(); if(!dg){pub.click(); await sl(1500); dg=dlg();}
 if(!dg){out.err='nodialog'; return out;}
 out.dlg=dg.innerText.replace(/\n/g,' ').slice(0,80);
 const btn=t=>[...dg.querySelectorAll('button,[role=button]')].find(e=>e.textContent.trim()==t);
 if(!out.dlg.includes(want)){btn('취소').click(); out.err='wrongdate'; return out;}
 btn('확인').click(); await sl(3000); out.after=location.href.split('/').slice(-2).join('/');
 return out;
};
window.__NEW = async ()=>{const sl=ms=>new Promise(s=>setTimeout(s,ms)); const s=document.querySelector('span.CwaK9'); const btn=s.closest('[role=button],[jsaction],button')||s; ['mousedown','mouseup','click'].forEach(t=>btn.dispatchEvent(new MouseEvent(t,{bubbles:true}))); for(let i=0;i<20&&!/post\/edit/.test(location.href);i++) await sl(500); return location.href;};
'ok'
