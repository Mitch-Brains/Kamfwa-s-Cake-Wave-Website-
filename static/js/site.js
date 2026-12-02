document.addEventListener('DOMContentLoaded',()=>{
  const menu=document.querySelector('.menu-toggle');
  const nav=document.querySelector('.main-nav');
  if(menu&&nav)menu.addEventListener('click',()=>{const open=nav.classList.toggle('open');menu.setAttribute('aria-expanded',String(open));menu.textContent=open?'×':'☰'});
  document.querySelectorAll('[data-cake-name][data-cake-price][data-cake-slug]').forEach(link=>link.addEventListener('click',()=>{
    const cakePage=new URL(`/cakes/${link.dataset.cakeSlug}`,window.location.origin).href;
    const message=`Hello! I would like to enquire about the ${link.dataset.cakeName} cake inspiration.\n\nDisplayed price: ${link.dataset.cakePrice}\n\nCake page: ${cakePage}\n\nI would like to discuss the design, customisation and availability.`;
    const target=new URL(link.href);target.searchParams.set('text',message);link.href=target.toString();
  }));
  const chips=[...document.querySelectorAll('.filter-chip')];
  const cards=[...document.querySelectorAll('#cake-grid .cake-card')];
  const empty=document.querySelector('.empty-state');
  chips.forEach(chip=>chip.addEventListener('click',()=>{
    chips.forEach(item=>item.classList.remove('active'));chip.classList.add('active');
    let shown=0;cards.forEach(card=>{const match=chip.dataset.filter==='all'||card.dataset.category===chip.dataset.filter;card.hidden=!match;if(match)shown++});
    if(empty)empty.hidden=shown>0;
  }));
  const photo=document.getElementById('photo'),preview=document.getElementById('preview'),copy=document.getElementById('upload-copy');
  if(photo&&preview)photo.addEventListener('change',()=>{const file=photo.files&&photo.files[0];if(file){preview.src=URL.createObjectURL(file);preview.hidden=false;if(copy)copy.hidden=true}});
});
