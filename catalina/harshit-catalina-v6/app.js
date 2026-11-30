(() => {
  const P = window.PORTFOLIO || {};
  const desktop = document.getElementById('desktop');
  const safari = document.getElementById('showcase-window');
  const dragHandle = document.getElementById('drag-handle');
  const menuPopover = document.getElementById('menu-popover');
  const statusPopover = document.getElementById('status-popover');
  const contextMenu = document.getElementById('context-menu');
  const aboutDialog = document.getElementById('about-dialog');
  const launchpad = document.getElementById('launchpad');
  const spotlight = document.getElementById('spotlight');
  const dock = document.getElementById('dock');
  const toastEl = document.getElementById('app-toast');
  const sectionNames = ['home','about','experience','projects','contact'];
  let currentSection = 'home';
  let sectionHistory = ['home'];
  let historyIndex = 0;
  let previousRect = null;
  let dragState = null;
  let zCounter = 1900;
  let toastTimer = null;
  const SOUNDS = {
    click: new Audio('./public/sounds/click.wav'),
    menu: new Audio('./public/sounds/menu.wav'),
    open: new Audio('./public/sounds/open.wav'),
    close: new Audio('./public/sounds/close.wav'),
    minimize: new Audio('./public/sounds/minimize.wav'),
    trash: new Audio('./public/sounds/trash.wav')
  };
  let soundEnabled = localStorage.getItem('harshit-ui-sounds') !== 'off';
  Object.values(SOUNDS).forEach(a => { a.preload='auto'; a.volume=.42; });
  function playSound(name, volume){
    if(!soundEnabled || !SOUNDS[name]) return;
    const base=SOUNDS[name];
    const a=base.cloneNode();
    a.volume=typeof volume==='number'?volume:base.volume;
    a.play().catch(()=>{});
  }

  const MCM = 'https://raw.githubusercontent.com/vinceliuice/McMojave-circle/master/src/apps/scalable/';
  const FALLBACK_ICON = ''; // no shared placeholder: each app has its own fallback
  const ICONS = {
    finder: 'https://commons.wikimedia.org/wiki/Special:Redirect/file/Finder_icon_macOS_Yosemite.png',
    launchpad: 'https://icons.iconarchive.com/icons/dtafalonso/yosemite-flat/128/Launchpad-icon.png',
    safari: 'https://icons.iconarchive.com/icons/dtafalonso/yosemite-flat/128/Safari-icon.png',
    mail: 'https://icons.iconarchive.com/icons/dtafalonso/yosemite-flat/128/Mail-icon.png',
    contacts: 'https://icons.iconarchive.com/icons/dtafalonso/yosemite-flat/128/Contacts-icon.png',
    calendar: 'https://icons.iconarchive.com/icons/dtafalonso/yosemite-flat/128/Calendar-icon.png',
    reminders: 'https://icons.iconarchive.com/icons/johanchalibert/mac-osx-yosemite/128/reminders-icon.png',
    notes: 'https://icons.iconarchive.com/icons/ccard3dev/dynamic-yosemite/128/Notes-icon.png',
    maps: 'https://icons.iconarchive.com/icons/dtafalonso/yosemite-flat/128/Maps-icon.png',
    messages: 'https://icons.iconarchive.com/icons/rud3boy/mac-apps/128/messages-icon.png',
    facetime: 'https://icons.iconarchive.com/icons/dtafalonso/yosemite-flat/128/Facetime-icon.png',
    photos: 'https://icons.iconarchive.com/icons/alienvalley/osx-dock-replacement/128/photos-icon.png',
    preview: 'https://icons.iconarchive.com/icons/dtafalonso/yosemite-flat/128/Preview-icon.png',
    music: 'https://icons.iconarchive.com/icons/dtafalonso/yosemite-flat/128/Music-icon.png',
    podcasts: 'https://icons.iconarchive.com/icons/ampeross/smooth/128/Podcasts-icon.png',
    tv: MCM + 'xawtv.svg',
    books: 'https://icons.iconarchive.com/icons/dtafalonso/yosemite-flat/128/iBooks-icon.png',
    news: MCM + 'newsflash.svg',
    stocks: MCM + 'utilities-system-monitor.svg',
    home: MCM + 'home-assistant.svg',
    voicememos: MCM + 'gnome-sound-recorder.svg',
    quicktime: MCM + 'org.gnome.Showtime.svg',
    photobooth: MCM + 'cheese.svg',
    textedit: 'https://icons.iconarchive.com/icons/johanchalibert/mac-osx-yosemite/128/textedit-icon.png',
    imagecapture: MCM + 'scanner.svg',
    dictionary: 'https://icons.iconarchive.com/icons/dtafalonso/yosemite-flat/128/Dictionary-icon.png',
    fontbook: 'https://icons.iconarchive.com/icons/dtafalonso/yosemite-flat/128/Font-Book-icon.png',
    timemachine: MCM + 'timeshift.svg',
    appstore: 'https://icons.iconarchive.com/icons/johanchalibert/mac-osx-yosemite/128/appstore-icon.png',
    settings: 'https://icons.iconarchive.com/icons/johanchalibert/mac-osx-yosemite/128/system-preferences-icon.png',
    terminal: 'https://icons.iconarchive.com/icons/ccard3dev/dynamic-yosemite/128/Utilities-Terminal-icon.png',
    calculator: 'https://icons.iconarchive.com/icons/ccard3dev/dynamic-yosemite/128/Calculator-icon.png',
    siri: 'https://icons.iconarchive.com/icons/pelfusion/folded-flat/128/Siri-icon.png',
    missioncontrol: 'https://icons.iconarchive.com/icons/johanchalibert/mac-osx-yosemite/128/missioncontrol-icon.png',
    trash: 'https://icons.iconarchive.com/icons/ramotion/custom-mac-os/128/Trash-empty-icon.png'
  };
  const FALLBACK_ICONS = {
    finder: MCM+'file-manager.svg', launchpad: MCM+'applications-system.svg', safari: MCM+'safari.svg',
    mail: MCM+'internet-mail.svg', contacts: MCM+'addressbook.svg', calendar: MCM+'calendar.svg',
    reminders: MCM+'gnome-todo.svg', notes: MCM+'beaver-notes.svg', maps: MCM+'gnome-maps.svg',
    messages: MCM+'org.kde.neochat.svg', facetime: MCM+'xwaylandvideobridge.svg', photos: MCM+'photoflare.svg',
    preview: MCM+'app-icon-preview.svg', music: MCM+'gnome-music.svg', podcasts: MCM+'accessories-podcast.svg',
    tv: MCM+'xawtv.svg', books: MCM+'gnome-books.svg', news: MCM+'newsflash.svg', stocks: MCM+'utilities-system-monitor.svg',
    home: MCM+'home-assistant.svg', voicememos: MCM+'gnome-sound-recorder.svg', quicktime: MCM+'org.gnome.Showtime.svg',
    photobooth: MCM+'cheese.svg', textedit: MCM+'accessories-text-editor.svg', imagecapture: MCM+'scanner.svg',
    dictionary: MCM+'accessories-dictionary.svg', fontbook: MCM+'fonts.svg', timemachine: MCM+'timeshift.svg',
    appstore: MCM+'softwarecenter.svg', settings: MCM+'preferences-system.svg', terminal: MCM+'terminal.svg',
    calculator: MCM+'pcbcalculator.svg', siri: MCM+'qtassistant.svg', missioncontrol: MCM+'io.missioncenter.MissionCenter.svg',
    trash: 'https://icons.iconarchive.com/icons/ramotion/custom-mac-os/128/Trash-empty-icon.png'
  };

  const APPS = [
    ['finder','Finder'],['launchpad','Launchpad'],['safari','Safari'],['mail','Mail'],['contacts','Contacts'],['calendar','Calendar'],['reminders','Reminders'],['notes','Notes'],['maps','Maps'],['messages','Messages'],['facetime','FaceTime'],['photos','Photos'],['preview','Preview'],['music','Music'],['podcasts','Podcasts'],['tv','TV'],['books','Books'],['news','News'],['stocks','Stocks'],['home','Home'],['voicememos','Voice Memos'],['quicktime','QuickTime Player'],['photobooth','Photo Booth'],['textedit','TextEdit'],['imagecapture','Image Capture'],['dictionary','Dictionary'],['fontbook','Font Book'],['timemachine','Time Machine'],['appstore','App Store'],['settings','System Preferences'],['terminal','Terminal'],['calculator','Calculator'],['siri','Siri'],['missioncontrol','Mission Control']
  ];
  const DOCK_LAYOUT = [['finder','Finder'],['settings','System Preferences'],['sep'],['safari','Safari'],['music','Music'],['siri','Siri'],['sep'],['downloads','Downloads'],['launchpad','Launchpad'],['appstore','App Store'],['sep'],['preview','Preview'],['missioncontrol','Mission Control'],['trash','Trash']];

  const escapeHTML = value => String(value ?? '').replace(/[&<>'"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]));
  function toast(message, ms=1700){ clearTimeout(toastTimer); toastEl.textContent = message; toastEl.classList.remove('hidden'); toastTimer=setTimeout(()=>toastEl.classList.add('hidden'),ms); }
  function openExternal(url, label='link'){
    if (!url || url === '#') { toast(`Add your ${label} URL in content.js`); return; }
    window.open(url,'_blank','noopener,noreferrer');
  }
  document.addEventListener('pointerdown',e=>{const hit=e.target.closest('button,a,.nav-link,.project-row,.contact-list button,.file-tile');if(!hit||hit.closest('.dock')||hit.closest('.desktop-shortcut')||hit.classList.contains('traffic'))return;playSound('click',.25);},{capture:true});

  // Content
  document.getElementById('showcase-year').textContent = P.year || "'26";
  document.getElementById('about-subtitle').textContent = `${P.title || 'Student Developer & Builder'} — ${P.location || 'Pune, India'}`;
  const aboutCopy = document.getElementById('about-copy');
  (P.about || []).forEach(t => { const p=document.createElement('p'); p.textContent=t; aboutCopy.appendChild(p); });
  const experienceList=document.getElementById('experience-list');
  (P.experience||[]).forEach(item=>{
    const row=document.createElement('div'); row.className='experience-item';
    row.innerHTML=`<div class="experience-meta">${escapeHTML(item.period)}</div><div><strong>${escapeHTML(item.role)}</strong><div class="experience-org">${escapeHTML(item.org)}</div><p>${escapeHTML(item.body)}</p></div>`;
    experienceList.appendChild(row);
  });
  const projectList=document.getElementById('project-list');
  (P.projects||[]).forEach(project=>{
    const row=document.createElement('div'); row.className='project-row';
    row.innerHTML=`<div><h3>${escapeHTML(project.name)}</h3><div class="project-meta">${escapeHTML(project.meta)}</div></div><p>${escapeHTML(project.description)}</p><div class="project-actions"><button data-link="live">Live</button><button data-link="github">GitHub</button></div><div class="project-details">${project.image?`<img src="${escapeHTML(project.image)}" alt="${escapeHTML(project.name)} screenshot"/>`:''}</div>`;
    row.addEventListener('click',e=>{ if(e.target.closest('[data-link]')) return; row.classList.toggle('expanded'); });
    row.querySelector('[data-link="live"]').addEventListener('click',e=>{e.stopPropagation();openExternal(project.live,'live project');});
    row.querySelector('[data-link="github"]').addEventListener('click',e=>{e.stopPropagation();openExternal(project.github,'GitHub');});
    projectList.appendChild(row);
  });
  document.querySelectorAll('.resume-link,#resume-top').forEach(a=>{ if(P.resume) a.href=P.resume; });

  const contacts={
    github:[P.github,'GitHub'],linkedin:[P.linkedin,'LinkedIn'],x:[P.x,'X / Twitter'],email:[P.email?`mailto:${P.email}`:'#','email']
  };
  for (const [key,[url,label]] of Object.entries(contacts)) {
    const btn=document.getElementById(`contact-${key}`), lab=document.getElementById(`${key}-label`);
    if (lab) lab.textContent = url && url !== '#' ? url.replace(/^mailto:/,'').replace(/^https?:\/\//,'') : `Add ${label} in content.js`;
    if(btn) btn.addEventListener('click',()=>{ if(key==='email'){ if(P.email) location.href=`mailto:${P.email}`; else toast('Add your email in content.js'); } else openExternal(url,label); });
  }
  document.getElementById('favorite-github').addEventListener('click',()=>openExternal(P.github,'GitHub'));

  // Single Showcase navigation like Henry's structure, plus Safari history.
  const addressText=document.querySelector('.address-text');
  const backBtn=document.getElementById('nav-back'), forwardBtn=document.getElementById('nav-forward');
  function updateHistoryButtons(){ backBtn.classList.toggle('muted',historyIndex<=0); forwardBtn.classList.toggle('muted',historyIndex>=sectionHistory.length-1); }
  function showSection(name,{push=true}={}){
    if(!sectionNames.includes(name)) name='home';
    currentSection=name;
    document.querySelectorAll('.section-page').forEach(p=>p.classList.toggle('active',p.dataset.page===name));
    document.querySelectorAll('.nav-link').forEach(l=>l.classList.toggle('active',l.dataset.section===name));
    document.getElementById('showcase-content').scrollTop=0;
    addressText.textContent=name==='home'?'harshitverma.dev':`harshitverma.dev/${name}`;
    if(push){ sectionHistory=sectionHistory.slice(0,historyIndex+1); if(sectionHistory[historyIndex]!==name){sectionHistory.push(name);historyIndex++;} }
    updateHistoryButtons();
  }
  document.querySelectorAll('[data-section]').forEach(el=>el.addEventListener('click',e=>{e.preventDefault();showSection(el.dataset.section);}));
  backBtn.addEventListener('click',()=>{if(historyIndex>0){historyIndex--;showSection(sectionHistory[historyIndex],{push:false});}});
  forwardBtn.addEventListener('click',()=>{if(historyIndex<sectionHistory.length-1){historyIndex++;showSection(sectionHistory[historyIndex],{push:false});}});
  document.getElementById('reload').addEventListener('click',()=>{ const content=document.getElementById('showcase-content'); content.style.opacity='.3'; setTimeout(()=>content.style.opacity='1',170); });
  document.getElementById('sidebar-toggle').addEventListener('click',()=>document.getElementById('browser-page').classList.toggle('sidebar-hidden'));
  document.getElementById('share-button').addEventListener('click',()=>navigator.clipboard?.writeText(location.href).then(()=>toast('Page address copied')).catch(()=>toast('Share: harshitverma.dev')));
  document.getElementById('new-tab-button').addEventListener('click',()=>toast('New tabs are disabled in portfolio mode.'));
  document.getElementById('tabs-button').addEventListener('click',()=>toast('1 Tab — Harshit Verma — Showcase'));

  // Safari window controls / dragging
  document.getElementById('close-window').addEventListener('click',()=>{playSound('close',.42);safari.classList.add('closed');});
  document.getElementById('minimize-window').addEventListener('click',()=>{playSound('minimize',.4);safari.classList.add('minimized');});
  document.getElementById('maximize-window').addEventListener('click',()=>{playSound('click',.28);
    if(safari.classList.contains('maximized')){safari.classList.remove('maximized'); if(previousRect) Object.assign(safari.style,previousRect); previousRect=null;}
    else{previousRect={left:safari.style.left,top:safari.style.top,width:safari.style.width,height:safari.style.height,transform:safari.style.transform}; safari.classList.add('maximized');}
  });
  function enableDrag(el,handle){
    let state=null;
    handle.addEventListener('mousedown',e=>{
      if(e.target.closest('button,input,a'))return;
      if(el.classList.contains('maximized'))return;
      const r=el.getBoundingClientRect(); el.style.left=`${r.left}px`;el.style.top=`${r.top}px`;el.style.transform='none'; state={dx:e.clientX-r.left,dy:e.clientY-r.top}; bringToFront(el);
    });
    addEventListener('mousemove',e=>{if(!state)return;const maxX=innerWidth-el.offsetWidth-7,maxY=innerHeight-el.offsetHeight-7;el.style.left=`${Math.max(5,Math.min(maxX,e.clientX-state.dx))}px`;el.style.top=`${Math.max(25,Math.min(maxY,e.clientY-state.dy))}px`;});
    addEventListener('mouseup',()=>state=null);
  }
  enableDrag(safari,dragHandle);
  function bringToFront(el){zCounter++; el.style.zIndex=zCounter;}
  document.querySelectorAll('.utility-window').forEach(w=>{ enableDrag(w,w.querySelector('.app-drag-handle')); w.addEventListener('mousedown',()=>bringToFront(w)); w.querySelectorAll('.utility-close').forEach(b=>b.addEventListener('click',()=>{playSound('close',.36);w.classList.add('hidden');})); });

  // Dock + Launchpad
  function appRecord(id){return APPS.find(([k])=>k===id)||[id,id[0].toUpperCase()+id.slice(1)];}
  function makeDockItem(id,label){
    const btn=document.createElement('button');btn.className='dock-item';btn.dataset.dock=id;btn.setAttribute('aria-label',label);
    if(id==='downloads') btn.innerHTML=`<div class="dock-spacer-folder"></div><span class="dock-label">Downloads</span>`;
    else btn.innerHTML=`<img src="${ICONS[id]||ICONS.finder}" alt=""/><span class="dock-label">${label}</span>${id==='safari'?'<span class="running-dot"></span>':''}`;
    btn.querySelector('img')?.addEventListener('error',e=>{const img=e.currentTarget;if(!img.dataset.fallback&&FALLBACK_ICONS[id]){img.dataset.fallback='1';img.src=FALLBACK_ICONS[id];return;}img.style.display='none';btn.classList.add('icon-missing');btn.dataset.initial=(label||id).slice(0,1).toUpperCase();});
    btn.addEventListener('click',()=>{ bounce(btn); openApp(id); });
    btn.addEventListener('contextmenu',e=>{e.preventDefault();playSound('menu',.26);showDockContext(e,id,label);});
    return btn;
  }
  for(const item of DOCK_LAYOUT){ if(Array.isArray(item)&&item[0]==='sep'){const sep=document.createElement('div');sep.className='dock-separator';dock.appendChild(sep);continue;} const id=item[0],label=item[1];dock.appendChild(makeDockItem(id,label)); }
  function bounce(btn){btn.classList.remove('bounce');void btn.offsetWidth;btn.classList.add('bounce');setTimeout(()=>btn.classList.remove('bounce'),650);}
  dock.addEventListener('mousemove',e=>{
    const items=[...dock.querySelectorAll('.dock-item')];
    items.forEach(item=>{const r=item.getBoundingClientRect();const d=Math.abs(e.clientX-(r.left+r.width/2));const influence=Math.max(0,1-d/92);item.style.setProperty('--dock-scale',(1+influence*.26).toFixed(3));item.style.setProperty('--dock-y',`${(-influence*5).toFixed(1)}px`);});
  });
  dock.addEventListener('mouseleave',()=>dock.querySelectorAll('.dock-item').forEach(i=>{i.style.setProperty('--dock-scale','1');i.style.setProperty('--dock-y','0px');}));

  const launchpadGrid=document.getElementById('launchpad-grid');
  function appIconURL(id){ return ICONS[id] || FALLBACK_ICONS[id] || ''; }
  function installIconFallback(img,id,label){
    img.addEventListener('error',()=>{
      if(!img.dataset.fallback && FALLBACK_ICONS[id] && img.src !== FALLBACK_ICONS[id]){
        img.dataset.fallback='1'; img.src=FALLBACK_ICONS[id]; return;
      }
      // Last resort is app-specific text, never a duplicated placeholder image.
      img.style.display='none';
      const tile=img.parentElement;
      if(tile && !tile.querySelector('.icon-last-resort')){
        const fallback=document.createElement('span'); fallback.className='icon-last-resort';
        fallback.textContent=(label||id).split(/\s+/).map(x=>x[0]).join('').slice(0,2).toUpperCase();
        tile.prepend(fallback);
      }
    });
  }
  APPS.forEach(([id,label])=>{
    const b=document.createElement('button'); b.className='launchpad-app'; b.dataset.app=id;
    b.innerHTML=`<span class="launchpad-icon-frame"><img src="${appIconURL(id)}" alt="${label} icon"/></span><span>${label}</span>`;
    const img=b.querySelector('img'); if(img) installIconFallback(img,id,label);
    b.addEventListener('click',()=>{launchpad.classList.add('hidden');openApp(id);}); launchpadGrid.appendChild(b);
  });
  document.getElementById('launchpad-search').addEventListener('input',e=>{const q=e.target.value.toLowerCase();launchpadGrid.querySelectorAll('.launchpad-app').forEach(b=>b.style.display=b.textContent.toLowerCase().includes(q)?'flex':'none');});
  document.getElementById('launchpad-close').addEventListener('click',()=>{playSound('menu',.22);launchpad.classList.add('hidden');});
  launchpad.addEventListener('mousedown',e=>{if(e.target===launchpad||e.target.classList.contains('launchpad-blur'))launchpad.classList.add('hidden');});

  function openWindow(id){const el=document.getElementById(`${id}-window`);if(!el)return false;el.classList.remove('hidden');bringToFront(el);return true;}
  function openApp(id){
    closeTransient();
    if(id==='safari'){playSound('open',.3);safari.classList.remove('closed','minimized');bringToFront(safari);return;}
    if(id==='launchpad'){playSound('menu',.28);launchpad.classList.remove('hidden');document.getElementById('launchpad-search').value='';setTimeout(()=>document.getElementById('launchpad-search').focus(),70);return;}
    if(id==='finder'||id==='notes'||id==='terminal'){playSound('open',.3);openWindow(id); if(id==='terminal')setTimeout(()=>document.getElementById('terminal-input').focus(),70);return;}
    if(id==='settings'){playSound('open',.28);aboutDialog.classList.remove('hidden');return;}
    if(id==='siri'){showStatus('siri');return;}
    if(id==='missioncontrol'){playSound('menu',.28);document.querySelectorAll('.utility-window:not(.hidden),#showcase-window:not(.closed)').forEach((w,i)=>{w.animate([{filter:'brightness(1)'},{filter:'brightness(.83)'},{filter:'brightness(1)'}],{duration:360,delay:i*35});});toast('Mission Control');return;}
    if(id==='mail'||id==='messages'||id==='facetime'||id==='contacts'){safari.classList.remove('closed','minimized');showSection('contact');bringToFront(safari);toast(`${appRecord(id)[1]} opened Contact in Safari.`);return;}
    if(id==='photos'||id==='preview'){safari.classList.remove('closed','minimized');showSection('about');bringToFront(safari);setTimeout(()=>document.querySelector('.portfolio-figure')?.scrollIntoView({behavior:'smooth',block:'center'}),120);toast(`${appRecord(id)[1]} opened the portfolio image.`);return;}
    if(id==='appstore'){safari.classList.remove('closed','minimized');showSection('projects');bringToFront(safari);return;}
    if(id==='calendar'){showStatus('clock');return;}
    if(id==='downloads'){toast('Downloads — 0 items');return;}
    if(id==='trash'){playSound('trash',.32);toast('Trash is empty.');return;}
    toast(`${appRecord(id)[1]} is installed, but not needed for the Showcase.`);
  }

  function showDockContext(e,id,label){
    contextMenu.innerHTML='';
    [['Open',()=>openApp(id)],['separator'],['Options',null],['Show in Finder',()=>openApp('finder')],['separator'],[`Quit ${label}`,()=>id==='safari'&&safari.classList.add('closed')]].forEach(item=>{if(item[0]==='separator'){const s=document.createElement('div');s.className='separator';contextMenu.appendChild(s);return;}const b=document.createElement('button');b.textContent=item[0];if(item[1])b.addEventListener('click',()=>{contextMenu.classList.add('hidden');item[1]();});contextMenu.appendChild(b);});
    contextMenu.style.left=`${Math.min(innerWidth-205,e.clientX)}px`;contextMenu.style.top=`${Math.max(28,e.clientY-145)}px`;contextMenu.classList.remove('hidden');
  }

  // Desktop portfolio shortcut
  const portfolioShortcut=document.getElementById('portfolio-shortcut');
  portfolioShortcut.addEventListener('click',e=>{e.stopPropagation();document.querySelectorAll('.desktop-shortcut').forEach(x=>x.classList.remove('selected'));portfolioShortcut.classList.add('selected');playSound('click',.24);});
  portfolioShortcut.addEventListener('dblclick',e=>{e.stopPropagation();playSound('open',.36);openApp('safari');showSection('home');});
  portfolioShortcut.addEventListener('keydown',e=>{if(e.key==='Enter'){playSound('open',.36);openApp('safari');showSection('home');}});
  portfolioShortcut.addEventListener('contextmenu',e=>{e.preventDefault();playSound('menu',.24);contextMenu.innerHTML='';[['Open',()=>{openApp('safari');showSection('home');}],['separator'],['Get Info',()=>toast('Harshit Verma — Showcase 2026')],['Show Original',()=>openApp('finder')]].forEach(item=>{if(item[0]==='separator'){const sep=document.createElement('div');sep.className='separator';contextMenu.appendChild(sep);return;}const b=document.createElement('button');b.textContent=item[0];b.addEventListener('click',()=>{contextMenu.classList.add('hidden');item[1]();});contextMenu.appendChild(b);});contextMenu.style.left=`${Math.min(innerWidth-205,e.clientX)}px`;contextMenu.style.top=`${Math.min(innerHeight-150,e.clientY)}px`;contextMenu.classList.remove('hidden');});
  desktop.addEventListener('mousedown',e=>{if(!e.target.closest('.desktop-shortcut'))portfolioShortcut.classList.remove('selected');});

  // Finder file interactions
  document.querySelectorAll('.file-tile').forEach(tile=>tile.addEventListener('dblclick',()=>{const f=tile.dataset.file;if(f==='showcase')openApp('safari');else if(f==='resume')window.open(P.resume||'./public/resume.pdf','_blank');else if(f==='balcony'){openApp('safari');showSection('about');}}));

  // terminal
  const termOut=document.getElementById('terminal-output'),termInput=document.getElementById('terminal-input');
  document.getElementById('terminal-login').textContent=new Date().toLocaleString();
  const commandMap={help:'Commands: help, whoami, projects, about, github, clear',whoami:'Harshit Verma — student developer & builder, Pune, India.',projects:'Seshat\nTokyo Balcony Portfolio\nOpen Source',about:'Building software, AI tools, interactive web experiences and 3D experiments.',github:'Opening GitHub…'};
  termInput.addEventListener('keydown',e=>{if(e.key!=='Enter')return;const cmd=termInput.value.trim();const line=document.createElement('div');line.textContent=`harshit@macbook ~ % ${cmd}`;termOut.appendChild(line);if(cmd==='clear')termOut.innerHTML='';else{const r=document.createElement('div');r.style.whiteSpace='pre-wrap';r.textContent=commandMap[cmd]||`zsh: command not found: ${cmd}`;termOut.appendChild(r);if(cmd==='github')openExternal(P.github,'GitHub');}termInput.value='';termOut.scrollTop=termOut.scrollHeight;});
  document.getElementById('note-date').textContent=new Date().toLocaleString('en-US',{weekday:'long',month:'long',day:'numeric',year:'numeric'});

  // macOS menus
  const menuData={
    apple:[['About This Mac','about'],['separator'],['System Preferences…','settings'],['App Store…','appstore'],['separator'],['Recent Items'],['separator'],['Force Quit…'],['separator'],['Sleep'],['Restart…'],['Shut Down…'],['separator'],[`Log Out ${P.name||'Harshit Verma'}…`]],
    safari:[['About Safari'],['Safari Extensions…'],['separator'],['Preferences…'],['separator'],['Services'],['separator'],['Hide Safari'],['Hide Others'],['Show All'],['separator'],['Quit Safari','quit']],
    file:[['New Window'],['New Private Window'],['Open File…'],['Open Location…'],['separator'],['Close Window'],['Save As…'],['Export as PDF…'],['Print…']],
    edit:[['Undo'],['Redo'],['separator'],['Cut'],['Copy'],['Paste'],['Select All'],['separator'],['Find']],
    view:[['Show Favorites Bar'],['Show Sidebar','sidebar'],['separator'],['Actual Size'],['Zoom In'],['Zoom Out'],['separator'],['Enter Full Screen','fullscreen']],
    history:[['Show All History'],['separator'],['Home','home'],['About','about'],['Projects','projects']],
    bookmarks:[['Show Start Page'],['separator'],['Showcase','home'],['GitHub','github'],['Resume','resume']],
    window:[['Minimize','minimize'],['Zoom','fullscreen'],['separator'],['Bring All to Front']],
    help:[['Safari Help'],['Privacy Report'],['separator'],['About this Showcase','about']]
  };
  function closeMenus(){menuPopover.classList.add('hidden');document.querySelectorAll('.menu-trigger').forEach(b=>b.classList.remove('menu-open'));}
  document.querySelectorAll('.menu-trigger[data-menu]').forEach(btn=>btn.addEventListener('click',e=>{e.stopPropagation();playSound('menu',.22);const items=menuData[btn.dataset.menu]||[];menuPopover.innerHTML='';items.forEach(([label,action])=>{if(label==='separator'){const s=document.createElement('div');s.className='separator';menuPopover.appendChild(s);return;}const b=document.createElement('button');b.innerHTML=`<span>${label}</span><span></span>`;b.addEventListener('click',()=>{closeMenus();menuAction(action,label);});menuPopover.appendChild(b);});const r=btn.getBoundingClientRect();menuPopover.style.left=`${Math.max(2,r.left)}px`;menuPopover.classList.remove('hidden');document.querySelectorAll('.menu-trigger').forEach(b=>b.classList.remove('menu-open'));btn.classList.add('menu-open');}));
  function menuAction(action,label){if(!action){toast(label);return;}if(sectionNames.includes(action))showSection(action);else if(action==='about')aboutDialog.classList.remove('hidden');else if(action==='settings')openApp('settings');else if(action==='appstore')openApp('appstore');else if(action==='github')openExternal(P.github,'GitHub');else if(action==='resume')window.open(P.resume||'./public/resume.pdf','_blank');else if(action==='sidebar')document.getElementById('browser-page').classList.toggle('sidebar-hidden');else if(action==='minimize')safari.classList.add('minimized');else if(action==='fullscreen')document.getElementById('maximize-window').click();else if(action==='quit')safari.classList.add('closed');}

  // Menu bar status controls
  document.querySelectorAll('[data-status]').forEach(btn=>btn.addEventListener('click',e=>{e.stopPropagation();playSound('menu',.2);showStatus(btn.dataset.status,btn);}));
  function showStatus(type,btn){
    closeMenus();statusPopover.innerHTML='';let html='';
    if(type==='wifi')html=`<h4>Wi‑Fi</h4><div class="status-row"><span>Wi‑Fi</span><span class="switch"></span></div><div class="status-row"><span>Portfolio Network</span><b>✓</b></div><div class="status-row"><span>Other Networks…</span><span>›</span></div><div class="status-row"><span>Open Network Preferences…</span></div>`;
    else if(type==='battery')html=`<h4>Battery</h4><div class="status-row"><span>Battery: 100%</span><b>Charged</b></div><div class="status-row"><span>Power Source</span><span>Power Adapter</span></div><div class="status-row"><span>Open Energy Saver Preferences…</span></div>`;
    else if(type==='volume')html=`<h4>Sound</h4><div class="status-row"><span>Volume</span><input class="slider" type="range" min="0" max="100" value="68"></div><button id="sound-toggle" class="status-row sound-toggle-row"><span>Play interface sound effects</span><b>${soundEnabled?'✓':''}</b></button><div class="status-row"><span>Output Device</span><span>MacBook Speakers</span></div>`;
    else if(type==='clock'){const d=new Date();html=`<h4>${d.toLocaleDateString('en-US',{weekday:'long',month:'long',day:'numeric'})}</h4><div class="status-row"><span>${d.getFullYear()}</span><span>${d.toLocaleTimeString('en-US',{hour:'numeric',minute:'2-digit'})}</span></div><div class="status-row"><span>Open Date & Time Preferences…</span></div>`;}
    else if(type==='notifications')html=`<h4>Notification Center</h4><div class="status-row"><span>No New Notifications</span></div><div class="status-row"><span>Do Not Disturb</span><span class="switch"></span></div>`;
    else if(type==='siri'){toast('Siri: “What can I help you with?”');return;}
    else if(type==='spotlight'){spotlight.classList.remove('hidden');setTimeout(()=>document.getElementById('spotlight-input').focus(),50);return;}
    statusPopover.innerHTML=html;if(type==='volume'){const st=document.getElementById('sound-toggle');st?.addEventListener('click',()=>{soundEnabled=!soundEnabled;localStorage.setItem('harshit-ui-sounds',soundEnabled?'on':'off');st.querySelector('b').textContent=soundEnabled?'✓':'';if(soundEnabled)playSound('click',.3);});}const r=btn?.getBoundingClientRect();statusPopover.style.right=`${Math.max(7,innerWidth-(r?.right||innerWidth)+2)}px`;statusPopover.classList.remove('hidden');
  }

  // Spotlight
  const spotlightInput=document.getElementById('spotlight-input'),spotlightResults=document.getElementById('spotlight-results');
  const searchItems=[...APPS.map(([id,label])=>({label,detail:'Application',icon:ICONS[id],action:()=>openApp(id)})),...sectionNames.map(s=>({label:s[0].toUpperCase()+s.slice(1),detail:'Showcase',icon:ICONS.safari,action:()=>{openApp('safari');showSection(s)}})),{label:'Resume.pdf',detail:'Document',icon:ICONS.preview,action:()=>window.open(P.resume||'./public/resume.pdf','_blank')}];
  function renderSpotlight(q=''){spotlightResults.innerHTML='';searchItems.filter(x=>!q||x.label.toLowerCase().includes(q.toLowerCase())||x.detail.toLowerCase().includes(q.toLowerCase())).slice(0,8).forEach((x,i)=>{const r=document.createElement('div');r.className='spotlight-result'+(i===0?' selected':'');r.innerHTML=`<img src="${x.icon||FALLBACK_ICON}" alt=""><div><b>${x.label}</b><br><small>${x.detail}</small></div><span>↩</span>`;const simg=r.querySelector('img');simg?.addEventListener('error',()=>{if(!simg.dataset.fallback){simg.dataset.fallback='1';simg.src=FALLBACK_ICON;}else{simg.style.visibility='hidden';}});r.addEventListener('click',()=>{spotlight.classList.add('hidden');x.action();});spotlightResults.appendChild(r);});}
  spotlightInput.addEventListener('input',()=>renderSpotlight(spotlightInput.value));spotlightInput.addEventListener('keydown',e=>{if(e.key==='Escape')spotlight.classList.add('hidden');if(e.key==='Enter'){spotlightResults.querySelector('.spotlight-result')?.click();}});spotlight.addEventListener('mousedown',e=>{if(e.target===spotlight)spotlight.classList.add('hidden');});renderSpotlight();

  // About This Mac
  document.getElementById('dialog-close').addEventListener('click',()=>aboutDialog.classList.add('hidden'));aboutDialog.addEventListener('mousedown',e=>{if(e.target===aboutDialog)aboutDialog.classList.add('hidden');});document.getElementById('system-report').addEventListener('click',()=>toast('MacBook Air — Apple silicon — 16 GB memory'));

  // Clock
  function updateClock(){const d=new Date();document.getElementById('clock').innerHTML=`${d.toLocaleDateString('en-US',{weekday:'short',month:'short',day:'numeric'})}&nbsp;&nbsp;${d.toLocaleTimeString('en-US',{hour:'numeric',minute:'2-digit'})}`;}
  updateClock();setInterval(updateClock,30000);

  // click-away, keyboard shortcuts
  function closeTransient(){statusPopover.classList.add('hidden');contextMenu.classList.add('hidden');}
  window.addEventListener('mousedown',e=>{if(!e.target.closest('.menu-popover')&&!e.target.closest('.menu-trigger'))closeMenus();if(!e.target.closest('.status-popover')&&!e.target.closest('[data-status]'))statusPopover.classList.add('hidden');if(!e.target.closest('.context-menu'))contextMenu.classList.add('hidden');});
  window.addEventListener('keydown',e=>{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){e.preventDefault();spotlight.classList.remove('hidden');spotlightInput.value='';renderSpotlight();setTimeout(()=>spotlightInput.focus(),30);}if(e.key==='Escape'){launchpad.classList.add('hidden');spotlight.classList.add('hidden');statusPopover.classList.add('hidden');closeMenus();}});

  // iframe relay for the outer Three.js scene
  ['mousemove','mousedown','mouseup'].forEach(type=>window.addEventListener(type,e=>window.parent.postMessage({type,clientX:e.clientX,clientY:e.clientY},'*')));
  ['keydown','keyup'].forEach(type=>window.addEventListener(type,e=>window.parent.postMessage({type,key:e.key},'*')));

  showSection('home',{push:false});
})();
