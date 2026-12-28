/* MINA Official: consent-gated, fixed public routes, no automatic or query-derived events. */
(() => {
 'use strict';
 const host='https://djnaoyaman.github.io', prefix='/premiumcuts/', site='premiumcuts';
 const measurement='G-H8FLV1B8H1', container='GTM-5C8NB8QH';
 const disable='ga-disable-'+measurement, legacyDisable='ga-disable-G-H3JRZ1NCM9';
 const consent='mina:consent:'+site+':v1';
 const internal=['mina:production','mina:opt-out','mina_internal','mina_analytics_disabled','mina.kpp.internal','kpp_internal','mina.kikizake.internal','buncho.analytics.qa',legacyDisable];
 const routes=window.PremiumMINARoutes;
 if (!routes || location.origin!==host || window.top!==window.self || !document.body ||
     window.PremiumAnalyticsPrivacy || window.gtag || window.google_tag_manager ||
     window.dataLayer!==undefined || document.querySelector('script[src*="googletagmanager.com/"]')) return;
 function route() {
  const path=location.pathname.replace(/\/index\.html$/,'/');
  const item=Object.hasOwn(routes,path) && routes[path];
  if (!path.startsWith(prefix) || !item || document.querySelector('link[rel="canonical"]')?.getAttribute('href')!==host+path ||
      document.querySelector('meta[name="robots"]')?.getAttribute('content')?.toLowerCase().includes('noindex')) return null;
  return {site_id:site, site_category:'music', content_group:item.content_group, content_id:item.content_id,
          page_location:host+path, page_title:'MINA | Premium Cuts | '+item.content_id, page_referrer:''};
 }
 if (!route()) return;
 let started=false, stopped=false, failed=false, lastPath=null, currentPage=null;
 const on=v=>v==='1'||v==='true';
 function choice() {
  try {
   const query=new URLSearchParams(location.search);
   if (query.get('mina_no_track')==='1'||query.get('mina_internal')==='1') localStorage.setItem('mina:production','1');
   if (!route() || navigator.webdriver || /CodexBrowser|HeadlessChrome/i.test(navigator.userAgent||'') ||
       navigator.globalPrivacyControl || navigator.doNotTrack==='1' || window.doNotTrack==='1' ||
       window.minaOptOut || window.__MINA_INTERNAL__ || (window[disable]&&!stopped) ||
       Object.keys(window).some(k=>k.startsWith('ga-disable-') && k!==disable && window[k]) ||
       internal.some(k=>on(localStorage.getItem(k))||on(sessionStorage.getItem(k))) ||
       localStorage.getItem('analytics_consent')==='denied' ||
       /(?:^|;\s*)(?:(?:mina_internal|mina_analytics_disabled|kpp_internal|mina:production|mina:opt-out|ga-disable-G-H3JRZ1NCM9)=(?:1|true)|analytics_consent=denied)(?:;|$)/.test(document.cookie) ||
       [...query.keys()].some(k=>/^(?:q|s|search|query|keyword)$|^(?:(?:qa|debug|preview|test|analytics|release|mina_preview|mina_internal|mina_no_track)(?:$|[_-])|gtm_)/i.test(k)) ||
       query.get('via')==='test' || /^#(?:preview|debug|qa|test|gtm_)/i.test(location.hash)) return 'blocked';
   return localStorage.getItem(consent)==='granted' ? 'granted' : 'denied';
  } catch { return 'blocked'; }
 }
 function stop(){if(started){stopped=true;window[disable]=true;}}
 function tag(){window.dataLayer.push(arguments);}
 function canSend(){
  if(stopped||failed||document.prerendering||choice()!=='granted'){if(started&&choice()!=='granted')stop();return false;}
  return true;
 }
 function publish(name,fields){
  const page=route();
  if(!started||!page||!canSend()||!currentPage||page.page_location!==currentPage.page_location) return false;
  tag('event',name,{...page,...fields,send_to:measurement});
  return true;
 }
 function start(page){
  if(started||!canSend())return;
  started=true;window.dataLayer=[];
  tag('consent','default',{analytics_storage:'granted',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied',personalization_storage:'denied'});
  tag('set',{...page,send_page_view:false,allow_google_signals:false,allow_ad_personalization_signals:false,ads_data_redaction:true,url_passthrough:false});
  window.dataLayer.push({'gtm.start':Date.now(),event:'gtm.js'});
  const script=document.createElement('script');script.async=true;script.referrerPolicy='no-referrer';
  script.src='https://www.googletagmanager.com/gtm.js?id='+container;
  script.onerror=()=>{failed=true;stop();refresh();};
  document.head.appendChild(script);
 }
 function view(){
  const page=route();
  if(!page||!canSend())return;
  try{
   start(page);
   if(!started||lastPath===page.page_location)return;
   currentPage=page;
   tag('set',page);
   if(publish('page_view',{}))lastPath=page.page_location;
  }catch{failed=true;stop();}
 }
 function check(){if(started&&choice()!=='granted')stop();refresh(false);}
 const exact=(v,values)=>typeof v==='string'&&values.includes(v);
 function song(v){return typeof v==='string' && /^[A-Za-z0-9_-]+$/.test(v) && Object.hasOwn(routes,prefix+'tracks/'+v+'.html');}
 function send(name,p={}){
  // This boundary rebuilds every payload from public IDs and fixed enumerations.
  if(!p||typeof p!=='object')return false;
  let fields;
  if(name==='pc_player_intent'&&exact(p.action,['toggle','stop','next','previous','song_select','queue_select','play_all','play_volume','reference_select']))
   fields={action:p.action,...(song(p.song_id)?{song_id:p.song_id}:{})};
  else if(name==='pc_playback_state'&&exact(p.state,['playing','paused','completed'])&&song(p.song_id))
   fields={state:p.state,song_id:p.song_id};
  else if(name==='playback_start'&&song(p.song_id))fields={content_type:'song',item_id:p.song_id};
  else if(name==='pc_catalog_filter'&&exact(p.filter_type,['feature-filter','series-filter','volume-filter','side-filter','sort']))
   fields={filter_type:p.filter_type};
  else if(name==='pc_destination_open'&&exact(p.destination,['youtube','cratediggin','suburbia_classica','other_external']))fields={destination:p.destination};
  else if(name==='site_transition'&&exact(p.destination,['cratediggin','suburbia_classica']))fields={destination_site_id:p.destination};
  else if(name==='share'&&exact(p.method,['native','copy']))fields={method:p.method,content_type:'page'};
  else return false;
  return publish(name,fields);
 }
 window.PremiumAnalyticsPrivacy=Object.freeze({view,check,send});
 const panel=document.createElement('section');
 panel.className='mina-analytics-consent';panel.setAttribute('aria-label','アクセス解析の設定');
 const button=label=>{const b=document.createElement('button');b.type='button';b.textContent=label;return b;};
 const toggle=button('アクセス解析の設定'), details=document.createElement('div');
 details.hidden=true;details.id='mina-analytics-details';
 toggle.setAttribute('aria-controls',details.id);toggle.setAttribute('aria-expanded','false');
 const yes=button('許可する'), no=button('許可しない');
 details.append(' 閲覧・再生・共有の利用状況をGoogle アナリティクスで集計し、サイト改善に利用します。検索語や入力内容は送信せず、広告には利用しません。許可するとCookieを使用します。18歳未満の方は保護者が選択してください。設定はいつでも変更できます。 ',yes,' ',no);
 panel.append(toggle,details);document.querySelector('footer').after(panel);
 function refresh(allowView=true){
  const c=choice();if(c!=='granted')stop();else if(allowView)view();
  yes.disabled=c==='blocked';
  toggle.setAttribute('aria-pressed',String(c==='granted'&&!failed&&!stopped));
  toggle.textContent='アクセス解析の設定　'+(failed?'読込失敗':c!=='granted'?'オフ':stopped?'次の表示からオン':'オン');
 }
 toggle.addEventListener('click',()=>{details.hidden=!details.hidden;toggle.setAttribute('aria-expanded',String(!details.hidden));refresh(false);});
 function choose(value){
  try{if(value==='denied'||choice()!=='blocked')localStorage.setItem(consent,value);}catch{stop();}
  details.hidden=true;toggle.setAttribute('aria-expanded','false');refresh();toggle.focus();
 }
 yes.addEventListener('click',()=>choose('granted'));no.addEventListener('click',()=>choose('denied'));
 // Popstate renders asynchronously; only player.js can record the successfully rendered new route.
 window.addEventListener('popstate',()=>{const page=route();if(page&&choice()!=='granted')stop();});
 ['storage','hashchange'].forEach(e=>window.addEventListener(e,()=>refresh(false)));
 window.addEventListener('pageshow',()=>refresh());
 ['visibilitychange','prerenderingchange'].forEach(e=>document.addEventListener(e,()=>refresh()));
 refresh();
})();
