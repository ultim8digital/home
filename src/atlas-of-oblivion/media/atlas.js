// A static page. Never store party codes in cookies, local storage, URLs for the store, or logs.
(() => {
  const $ = s => document.querySelector(s)
  const holder = $('body')
  const localeList = JSON.parse($('#langs').textContent)
  const normalized = s => s.toLowerCase().replaceAll('_', '-')
  function detect(){
    for(const n of navigator.languages || [navigator.language]) {
      const tag = normalized(n), family = tag.split('-')[0]
      const exact = localeList.find(x=>normalized(x)===tag)
      if(exact) return exact
      if(family==='zh') return /hant|tw|hk|mo/.test(tag)?'zh-Hant':'zh-Hans'
      if(family==='nb' || family==='nn') return 'no'
      if(family==='es' && tag!=='es') return 'es-MX'
      if(family==='pt')return tag==='pt'||tag.includes('-br')?'pt-BR':'pt-PT'
      const match = localeList.find(x=>normalized(x).split('-')[0]===family)
      if(match)return match
    }
    return 'en-US'
  }
  const prefix = holder.dataset.root
  const page = holder.dataset.route
  const locales = $('#languages')
  const local = location.protocol==='file:'
  const destination = code=>prefix+code+'/'+(page?page+'/':'')+(local?'index.html':'')
  const join = holder.dataset.join==='true'
  if(holder.dataset.detect==='true' && !join) {
    const target=detect()
    if(target!=='en-US') {location.replace(destination(target)+(location.hash==='#gallery'?'#gallery':''));return}
  }
  locales?.addEventListener('change',()=>{
    if(!localeList.includes(locales.value))return
    if(join)showJoin(locales.value)
    else location.assign(destination(locales.value)+(location.hash==='#gallery'?'#gallery':''))
  })
  const store='https://apps.apple.com/app/id6848230750'
  let status='expired'
  function showJoin(code){
    const data=JSON.parse($('#invites').textContent)[code]
    document.documentElement.lang=code
    document.documentElement.dir=/^(ur|ar|he)\b/.test(code)?'rtl':'ltr'
    locales.value=code
    locales.setAttribute('aria-label',data.language)
    document.title=data.joinTitle+' · '+data.name
    $('#join-title').textContent=data.joinTitle
    $('#join-state').textContent=data[status]
    $('#game-home').textContent=data.home
    $('#game-home').href=prefix+code+'/'+(local?'index.html':'')
    $('#join-link').textContent=data[holder.dataset.live==='true'?'apple':'soon']
  }
  if(join){
    const now=Math.floor(Date.now()/1000)
    const party=code=>{
      // GameKit accepts decimal codes or its unambiguous uppercase alphabet.
      const parts=/^([0-9A-Z]{2,6})-([0-9A-Z]{2,6})$/.exec(code||'')
      if(!parts||parts[0]!==code||parts[1].length!==parts[2].length)return false
      const digits=parts[1]+parts[2]
      return /^\d+$/.test(digits)||/^[2-9CFGHJMPQRVWX]+$/.test(digits)
    }
    const parts=/^#([0-9A-Z-]+)\.(\d{10})$/.exec(location.hash)
    const expiry=Number(parts?.[2])
    const params=new URLSearchParams(location.search)
    const valid=!location.hash?
      Array.from(params).length===2&&params.get('a')==='atlasduel'&&party(params.get('c')):
      !location.search&&party(parts?.[1])&&expiry>now&&expiry<=now+330
    status=valid?'join':'expired'
    if(history.replaceState && !local) history.replaceState({},'',location.pathname)
    else if(local && location.hash) location.hash=''
    showJoin(detect())
    if(valid && holder.dataset.live==='true'){
      $('#join-link').href=store
      location.replace(store)
    }else $('#join-link').hidden=!valid
    return
  }
  // Never fetch the movie or play audio before the visitor chooses to watch.
  const watch=$('#watch'),cinema=$('#cinema'),video=cinema?.querySelector('video')
  if(watch&&video&&cinema.showModal&&video.canPlayType('video/mp4')){
    watch.setAttribute('aria-haspopup','dialog')
    watch.setAttribute('aria-controls',cinema.id)
    watch.addEventListener('click',e=>{
      if(e.metaKey||e.ctrlKey||e.altKey||e.shiftKey||e.button)return
      e.preventDefault()
      cinema.showModal()
      if(!video.hasAttribute('src')){
        video.poster=video.dataset.poster
        video.src=video.dataset.src
      }
      video.play().catch(()=>{}) // The native play control remains available.
    })
    cinema.addEventListener('click',e=>{
      if(e.target===cinema||e.target.closest('button,a'))cinema.close()
    })
    cinema.addEventListener('close',()=>{
      video.pause()
      if(video.readyState)video.currentTime=0
    })
    video.addEventListener('error',()=>{
      if(!cinema.open)return
      cinema.close()
      location.hash='gallery'
    })
    window.addEventListener('pagehide',()=>video.pause())
  }
  const gallery=$('#gallery-list')
  if(!gallery)return
  const thumbs=Array.from(gallery.querySelectorAll('button'))
  if(!thumbs.length)return
  const active=$('#shot'),caption=$('#caption'),reader=$('#viewer')
  const panels=Array.from(document.querySelectorAll('#devices button'))
  const folded=$('#inner-shot'),second=$('#zoom-inner'),frames=$('#frames')
  let index=0,device='mac',viewing=active
  const file=(thumb,profile)=>thumb.dataset.src.replace(/\.webp$/,profile==='mac'?'.webp':'-'+profile+'.webp')
  const selectedName=()=>panels.find(el=>el.dataset.device===device).innerText
  function loadShot(target,button,thumb,profile){
    const src=file(thumb,profile)
    if(target.getAttribute('src')!==src)target.src=src
    const suffix=profile==='inner'?' · 669 × 951':profile==='outer'?' · 678 × 466':''
    target.alt=thumb.dataset.alt+' · '+selectedName()+suffix
    button.setAttribute('aria-label',target.alt)
  }
  function display(i,focus){
    index=(i+thumbs.length)%thumbs.length
    const thumb=thumbs[index]
    for(const button of thumbs)button.setAttribute('aria-pressed',String(button===thumb))
    if(focus)thumb.focus()
    const duo=device==='duo'
    frames.dataset.platform=device
    second.hidden=!duo
    loadShot(active,$('#zoom'),thumb,duo?'outer':device)
    if(duo)loadShot(folded,second,thumb,'inner')
    $('#position').textContent=String(index+1).padStart(2,'0')+' / '+String(thumbs.length).padStart(2,'0')
    caption.textContent=thumb.dataset.label
    if(reader?.open)expand(viewing)
  }
  const switchDevice=(panel,focus=false)=>{
    for(const button of panels)button.setAttribute('aria-pressed',String(button===panel))
    device=panel.dataset.device
    if(focus)panel.focus()
    display(index,false)
  }
  panels.forEach((button,i)=>{
    button.addEventListener('click',()=>switchDevice(button))
    button.addEventListener('keydown',event=>{
      const k=event.key
      if(!['ArrowRight','ArrowLeft','Home','End'].includes(k))return
      event.preventDefault()
      const to=k==='Home'?0:k==='End'?panels.length-1:(i+(k==='ArrowRight'?1:-1)+panels.length)%panels.length
      switchDevice(panels[to],true)
    })
  })
  thumbs.forEach((button,i)=>button.addEventListener('click',()=>display(i)))
  function key(e){
    const step=document.dir==='rtl'?-1:1
    if(e.key==='ArrowRight'||e.key==='ArrowLeft'){
      e.preventDefault()
      display(index+(e.key==='ArrowRight'?1:-1)*step,!reader?.open)
    }
  }
  gallery.addEventListener('keydown',key)
  $('#previous').addEventListener('click',()=>display(index-1))
  $('#next').addEventListener('click',()=>display(index+1))
  function expand(target){
    viewing=target
    const image=$('#large')
    image.src=target.src
    image.alt=target.alt
    if(reader&&!reader.open)reader.showModal()
  }
  $('#zoom').addEventListener('click',()=>expand(active))
  second.addEventListener('click',()=>expand(folded))
  display(0)
  reader?.addEventListener('keydown',key)
  reader?.addEventListener('click',e=>{
    if(e.target===reader||e.target.closest('button')) reader.close()
  })
  for(const box of [$('#zoom'),second,reader]){
    let x=0,y=0
    box?.addEventListener('touchstart',e=>{x=e.changedTouches[0].clientX;y=e.changedTouches[0].clientY},{passive:true})
    box?.addEventListener('touchend',e=>{
      const dx=e.changedTouches[0].clientX-x
      const dy=e.changedTouches[0].clientY-y
      if(Math.abs(dx)>55 && Math.abs(dx)>2*Math.abs(dy)){
        if(e.cancelable)e.preventDefault()
        display(index+(dx<0?1:-1)*(document.dir==='rtl'?-1:1))
      }
    },{passive:false})
  }
})()
