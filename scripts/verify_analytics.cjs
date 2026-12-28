const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const src=n=>fs.readFileSync('src/'+n+'.js','utf8');
const host='https://djnaoyaman.github.io',prefix='/premiumcuts/',id='001-a-01',key='mina:consent:premiumcuts:v1';
function fixture(opts={}){
 const listeners={},storage=new Map(Object.entries(opts.storage||{})),session=new Map(Object.entries(opts.session||{})),scripts=[],nodes=[];
 const loc=new URL(opts.url||host+prefix),canon={url:opts.canonical===undefined?host+loc.pathname.replace(/\/index\.html$/,'/'):opts.canonical};
 const store=m=>({getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,v)});
 const elem=tag=>{const n={tag,children:[],attrs:{},events:{},setAttribute(k,v){this.attrs[k]=v},append(...v){this.children.push(...v)},after(v){nodes.push(v)},addEventListener(k,f){this.events[k]=f},focus(){}};return n};
 const doc={body:elem('body'),cookie:opts.cookie||'',prerendering:opts.prerendering||false,head:{appendChild(n){scripts.push(n)}},
 querySelector(s){if(s==='footer')return elem('footer');if(s.includes('canonical'))return canon.url?{getAttribute:()=>canon.url}:null;if(s.includes('robots'))return opts.noindex?{getAttribute:()=> 'noindex'}:null;return null;},
 createElement:elem,addEventListener(k,f){(listeners[k]??=[]).push(f)},getElementById(){return {value:''}}};
 const window={PremiumMINARoutes:{[prefix]:{content_group:'home',content_id:'index'},[prefix+'tracks/'+id+'.html']:{content_group:'song',content_id:'tracks_'+id},[prefix+'tracks.html']:{content_group:'collection',content_id:'tracks'}},addEventListener(k,f){(listeners[k]??=[]).push(f)},...opts.window};
 window.top=opts.iframe?{}:window;window.self=window;
 const ctx={window,document:doc,location:loc,navigator:{userAgent:'Reader',...opts.navigator},localStorage:store(storage),sessionStorage:store(session),URL,URLSearchParams,TRACKS:[{id}],PREMIUM_MYSPIN:[],console};
 const run=n=>vm.runInContext(src(n),ctx);vm.createContext(ctx);run('analytics-privacy');run('analytics');
 const api=window.PremiumAnalyticsPrivacy;
 const events=()=>Array.from(window.dataLayer||[]).filter(a=>a[0]==='event');
 const section=nodes[0],toggle=section?.children[0],details=section?.children[1],yes=details?.children[1],no=details?.children[3];
 const navigate=path=>{loc.href=host+path;canon.url=host+loc.pathname;api?.view();};
 return {ctx,api,window,doc,loc,canon,storage,scripts,events,listeners,yes,no,toggle,navigate,run};
}
for(const opts of [{},{storage:{[key]:'denied'}},{storage:{[key]:'granted','mina:production':'1'}},{storage:{[key]:'granted','mina:opt-out':'true'}},
 {storage:{[key]:'granted','ga-disable-G-H3JRZ1NCM9':'true'}},{storage:{[key]:'granted'},cookie:'ga-disable-G-H3JRZ1NCM9=true'},
 {storage:{[key]:'granted'},window:{'ga-disable-G-H3JRZ1NCM9':true}},{storage:{[key]:'granted',analytics_consent:'denied'}},
 {storage:{[key]:'granted'},navigator:{webdriver:true}},{storage:{[key]:'granted'},navigator:{userAgent:'CodexBrowser'}},
 {storage:{[key]:'granted'},navigator:{userAgent:'HeadlessChrome'}},{storage:{[key]:'granted'},navigator:{globalPrivacyControl:true}},
 {storage:{[key]:'granted'},navigator:{doNotTrack:'1'}},{storage:{[key]:'granted'},url:host+prefix+'?q=PRIVATE'},
 {storage:{[key]:'granted'},url:host+prefix+'?mina_internal=1'},{storage:{[key]:'granted'},url:host+prefix+'?preview=1'},
 {storage:{[key]:'granted'},url:host+prefix+'?gtm_debug=1'},{storage:{[key]:'granted'},url:host+prefix+'#debug'},
 {storage:{[key]:'granted'},url:'http://localhost/premiumcuts/'},{storage:{[key]:'granted'},url:host+prefix+'404.html'},
 {storage:{[key]:'granted'},url:host+prefix+'unlisted.html'},{storage:{[key]:'granted'},canonical:host+prefix+'tracks.html'},
 {storage:{[key]:'granted'},noindex:true},{storage:{[key]:'granted'},iframe:true},{storage:{[key]:'granted'},prerendering:true},
 {storage:{[key]:'granted'},window:{gtag(){}}},{storage:{[key]:'granted'},session:{mina_internal:'1'}}]){
 const f=fixture(opts);f.api?.send('pc_player_intent',{action:'toggle',song_id:id});assert.equal(f.scripts.length,0,JSON.stringify(opts));assert.equal(f.events().length,0);
}
let f=fixture();assert.equal(f.scripts.length,0);f.yes.events.click();assert.equal(f.scripts.length,1);
assert.equal(f.scripts[0].src,'https://www.googletagmanager.com/gtm.js?id=GTM-5C8NB8QH');
assert.equal(f.scripts[0].referrerPolicy,'no-referrer');assert.equal(f.events().length,1);
const first=f.events()[0][2];assert.equal(first.send_to,'G-H8FLV1B8H1');assert.equal(first.site_id,'premiumcuts');assert.equal(first.page_location,host+prefix);assert.equal(first.page_referrer,'');
f.api.view();f.api.view();assert.equal(f.events().length,1);
f.navigate(prefix+'tracks/'+id+'.html');assert.equal(f.events().length,2);
f.navigate(prefix+'tracks/'+id+'.html?sort=title#top');assert.equal(f.events().length,2);
f.navigate(prefix);assert.equal(f.events().length,3);
f.api.send('pc_player_intent',{action:'toggle',song_id:id,private:'PRIVATE'});assert.equal(f.events().length,4);
f.api.send('pc_catalog_filter',{filter_type:'sort',value:'PRIVATE'});assert.equal(f.events().length,5);
f.api.send('share',{method:'native',url:'PRIVATE'});assert.equal(f.events().length,6);
f.api.send('pc_player_intent',{action:'PRIVATE',song_id:id});f.api.send('pc_playback_state',{state:'playing',song_id:'PRIVATE'});assert.equal(f.events().length,6);
f.api.send('pc_catalog_search',{query:'PRIVATE'});assert.equal(f.events().length,6);
assert.ok(!JSON.stringify(f.window.dataLayer).includes('PRIVATE'));
f.loc.href=host+prefix+'?q=PRIVATE';f.api.check();assert.equal(f.window['ga-disable-G-H8FLV1B8H1'],true);
f.loc.href=host+prefix;f.navigated=false;f.api.view();f.api.send('share',{method:'native'});assert.equal(f.events().length,6);
f=fixture({storage:{[key]:'granted'}});assert.equal(f.events().length,1);f.no.events.click();assert.equal(f.storage.get(key),'denied');assert.equal(f.window['ga-disable-G-H8FLV1B8H1'],true);f.api.send('share',{method:'native'});assert.equal(f.events().length,1);
f=fixture({storage:{[key]:'granted'}});const api=f.window.PremiumAnalytics;api.reset(id);api.intent('toggle',id);api.state('paused',id);api.state('completed',id);
for(const state of ['playing','playing','paused','paused','completed','playing','completed','completed'])api.state(state,id);
assert.deepEqual(f.events().filter(x=>x[1]==='pc_playback_state').map(x=>x[2].state),['playing','paused','playing','completed']);
assert.equal(f.events().filter(x=>x[1]==='playback_start').length,1);
const count=f.events().length;api.state('playing','PRIVATE');api.intent('PRIVATE','PRIVATE');assert.equal(f.events().length,count);
function click(p){const t={dataset:{},hasAttribute:()=>false,...p};f.listeners.click[0]({target:{closest:()=>t}})}
click({id:'pc-next'});click({dataset:{playId:id}});click({tagName:'A',href:host+'/cratediggin/?q=PRIVATE'});assert.equal(f.events().at(-1)[2].destination_site_id,'cratediggin');
const n=f.events().length;f.listeners.input[0]({target:{id:'search',value:'PRIVATE'}});assert.equal(f.events().length,n);
f.listeners.input[0]({target:{id:'series-filter',value:'PRIVATE'}});assert.equal(f.events().at(-1)[2].filter_type,'series-filter');assert.ok(!JSON.stringify(f.events()).includes('PRIVATE'));
f.run('analytics-privacy');f.run('analytics');assert.equal(f.listeners.click.length,1);
// Real player hooks and existing recording regression with a local event collector.
let harness=fs.readFileSync('scripts/verify_player.cjs','utf8');
harness=harness.replace("ctx.window.scrollTo=()=>{};", "ctx.window.scrollTo=()=>{};ctx.TRACKS=catalog.tracks;ctx.window.PremiumAnalyticsPrivacy={send:(n,p)=>analyticsCalls.push(['event',n,p])};");
harness=harness.replace("const fs=require", "const analyticsCalls=[];const fs=require");
harness=harness.replace("vm.createContext(ctx);", "vm.createContext(ctx);vm.runInContext(fs.readFileSync('src/analytics.js','utf8'),ctx);");
harness=harness.replace("console.log('PASS recording catalog;", "assert.ok(analyticsCalls.some(a=>a[1]==='pc_playback_state'&&a[2].state==='playing'));assert.ok(analyticsCalls.some(a=>a[1]==='pc_playback_state'&&a[2].state==='completed'));console.log('PASS recording catalog;");
vm.runInNewContext(harness,{require,console,URL,Map,Set,setTimeout,clearTimeout});
console.log('PASS consent, refusal, 27 exclusions, fixed allowlist, SPA page dedup, strict payload, playback, search omission and real player hooks');
