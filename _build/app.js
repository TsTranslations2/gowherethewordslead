{
const root=document.documentElement;
const set=m=>{root.classList.toggle('m-tl',m==='tl');for(const b of document.querySelectorAll('.seg button'))b.setAttribute('aria-pressed',b.dataset.mode===m);try{localStorage.setItem('mode',m)}catch(e){}};
for(const b of document.querySelectorAll('.seg button'))b.addEventListener('click',()=>set(b.dataset.mode));
if(document.querySelector('.seg'))set(root.classList.contains('m-tl')?'tl':'full');
}
document.addEventListener('click',e=>{for(const d of document.querySelectorAll('details.dd[open]'))if(!d.contains(e.target))d.removeAttribute('open')});
